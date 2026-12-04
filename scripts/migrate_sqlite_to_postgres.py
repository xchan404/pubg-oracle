"""
SQLite -> PostgreSQL data migration (one-off, idempotent).

    python scripts/migrate_sqlite_to_postgres.py \
        --source /mnt/pubg-data/backups/pubg_accounts_pre_pg.db \
        [--target postgresql+psycopg://user:pass@db:5432/pubg_oracle] \
        [--anonymize] [--truncate] [--batch-size 2000]

What it does
  1. Opens the SQLite file read-only (use a `.backup` copy, not the live file).
  2. Creates the schema on the target from the SQLAlchemy models (init_db).
  3. Copies every model table in foreign-key order, in batches, with
     INSERT ... ON CONFLICT DO NOTHING RETURNING <pk>, so re-running never
     duplicates rows. A source row whose key already exists is compared with
     the target row: identical = fine (re-run), different = MISMATCH (e.g. the
     app wrote rows before the copy). Stop api/bot/scheduler while migrating.
     --truncate empties the target tables first (full re-copy).
  4. Resets Postgres sequences to MAX(id) so new rows get fresh ids.
  5. Verifies: row counts per table, and min/max/sum spot checks on key
     columns. Exits with code 1 if anything differs.

--anonymize (for the submission copy): the course allows synthetic/test data
only, and scraped listings contain sellers' @handles, t.me links and phone
numbers. With this flag those are replaced by keyed hashes
(HMAC-SHA256 with ANON_SALT from the environment): the same handle always
maps to the same token, so repost/duplicate analytics still work, but the
original value cannot be read back. users.username / first_name /
telegram_id are hashed the same way. Values are never printed.

The target URL comes from --target or DATABASE_URL; the password is never
printed (URLs are shown with the password masked).
"""

import argparse
import hashlib
import hmac
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine, func, inspect, select, text, tuple_  # noqa: E402
from sqlalchemy.dialects import postgresql  # noqa: E402

# ── anonymization ──────────────────────────────────────────────────────────

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
PATTERNS = {
    "tme_invite": re.compile(r"(?:https?://)?(?:t|telegram)\.me/(?:\+|joinchat/)[A-Za-z0-9_-]+", re.I),
    # Private-channel message links: t.me/c/<internal channel id>/<message id>
    "tme_private": re.compile(r"(?:https?://)?(?:t|telegram)\.me/c/\d+(?:/\d+)?", re.I),
    "tme_link": re.compile(r"(?:https?://)?(?:t|telegram)\.me/[A-Za-z0-9_]{4,}", re.I),
    "wa_link": re.compile(r"(?:https?://)?(?:wa\.me|(?:api\.|chat\.)?whatsapp\.com)/\S+", re.I),
    # ASCII-only lookbehind: a handle glued to Arabic text ("كلم@name") must
    # still match, while e-mail domains ("name@gmail") must not.
    "at_handle": re.compile(r"(?<![A-Za-z0-9_.])@[A-Za-z][A-Za-z0-9_]{3,31}"),
    # Egyptian mobiles need a leading 0 or a +20/0020 prefix, so bare large
    # numbers (prices such as 120000000) are not mistaken for phones; the match
    # never starts with whitespace, so the space before a number is kept.
    "phone": re.compile(
        r"(?<!\d)(?:(?:\+|00)20[\s-]?0?|0)1[0125][\s-]?\d{3,4}[\s-]?\d{4}(?!\d)"
        r"|(?<!\d)\+\d{1,3}[\s-]?\d{6,12}(?!\d)"
    ),
}


class Anonymizer:
    def __init__(self, salt: str):
        if not salt:
            raise SystemExit("--anonymize needs ANON_SALT in the environment "
                             "(e.g. export ANON_SALT=$(openssl rand -hex 32))")
        self._key = salt.encode()
        self.counts = {k: 0 for k in PATTERNS} | {"user_fields": 0}

    def token(self, value: str, n: int = 10) -> str:
        return hmac.new(self._key, value.lower().encode(), hashlib.sha256).hexdigest()[:n]

    def number(self, value: Any) -> int:
        """Stable 15-digit stand-in for a numeric id."""
        digest = hmac.new(self._key, str(value).encode(), hashlib.sha256).hexdigest()
        return 10**14 + int(digest[:12], 16) % (9 * 10**14)

    def scrub_text(self, value: str | None) -> str | None:
        if not value:
            return value
        out = value
        replacements = {
            "tme_invite": lambda m: "t.me/+invite_" + self.token(m.group(0), 8),
            "tme_private": lambda m: "t.me/c/private_" + self.token(m.group(0), 8),
            "tme_link": lambda m: "t.me/user_" + self.token(m.group(0).rsplit("/", 1)[-1]),
            "wa_link": lambda m: "wa.me/anon_" + self.token(m.group(0), 8),
            "at_handle": lambda m: "@user_" + self.token(m.group(0)[1:]),
            "phone": lambda m: "<phone_" + self.token(m.group(0).translate(_ARABIC_DIGITS), 8) + ">",
        }
        for name, pattern in PATTERNS.items():
            if name != "phone":
                out, n = pattern.subn(replacements[name], out)
                if n:
                    self.counts[name] += 1
                continue
            # Phones may be written in Arabic-Indic digits: match on a
            # translated copy (same length) and replace only those spans, so
            # other digits in the listing (prices) are left untouched.
            spans = [(m.start(), m.end(), replacements[name](m))
                     for m in pattern.finditer(out.translate(_ARABIC_DIGITS))]
            if spans:
                self.counts[name] += 1
                for start, end, repl in reversed(spans):
                    out = out[:start] + repl + out[end:]
        return out

    def row(self, table: str, row: dict) -> dict:
        if table == "raw_messages" and "text" in row:
            row["text"] = self.scrub_text(row["text"])
        elif table == "ads" and "raw_text" in row:
            row["raw_text"] = self.scrub_text(row["raw_text"])
        elif table == "payments" and "proof_note" in row:
            row["proof_note"] = self.scrub_text(row["proof_note"])
        elif table == "users":
            if row.get("username"):
                row["username"] = "user_" + self.token(row["username"])
            if row.get("first_name"):
                row["first_name"] = "name_" + self.token(row["first_name"], 6)
            if row.get("telegram_id") is not None:
                row["telegram_id"] = self.number(row["telegram_id"])
            self.counts["user_fields"] += 1
        return row


# ── helpers ────────────────────────────────────────────────────────────────

def masked(engine) -> str:
    return engine.url.render_as_string(hide_password=True)


def spot_columns(table) -> list[str]:
    """Key columns worth comparing beyond the row count."""
    wanted = ["id", "message_id", "chat_id", "telegram_id", "date", "price_egp",
              "last_scraped_message_id", "created_at"]
    return [c for c in wanted if c in table.c]


def spot_values(conn, table, cols: list[str]) -> dict:
    out = {}
    for c in cols:
        col = table.c[c]
        row = conn.execute(select(func.min(col), func.max(col))).one()
        out[f"{c}.min"], out[f"{c}.max"] = row
        if c in ("price_egp", "message_id", "last_scraped_message_id"):
            total = conn.execute(select(func.sum(col))).scalar()
            out[f"{c}.sum"] = round(float(total), 2) if total is not None else None
    return out


def normalize(v: Any) -> Any:
    """Compare SQLite and Postgres values on the same footing."""
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, float):
        return round(v, 2)
    return v


def reset_sequences(conn, metadata) -> list[str]:
    done = []
    for table in metadata.sorted_tables:
        pk = list(table.primary_key.columns)
        pk_names = [c.name for c in pk]

        def key(r: dict, names: list[str] = pk_names) -> tuple:
            return tuple(r[n] for n in names)

        if len(pk) != 1 or not pk[0].autoincrement or pk[0].type.python_type is not int:
            continue
        seq = conn.execute(
            text("SELECT pg_get_serial_sequence(:t, :c)"),
            {"t": table.name, "c": pk[0].name},
        ).scalar()
        if not seq:
            continue
        conn.execute(text(
            f'SELECT setval(:s, COALESCE((SELECT MAX("{pk[0].name}") FROM "{table.name}"), 1), '
            f'(SELECT MAX("{pk[0].name}") FROM "{table.name}") IS NOT NULL)'
        ), {"s": seq})
        done.append(table.name)
    return done


# ── main ───────────────────────────────────────────────────────────────────

def migrate(source: Path, target_url: str, anonymize: bool = False,
            truncate: bool = False, batch_size: int = 2000) -> int:
    from database.db import init_db, make_engine
    from database.models import Base

    if not source.exists():
        raise SystemExit(f"source not found: {source}")

    src = create_engine(f"sqlite:///file:{source.as_posix()}?mode=ro&uri=true")
    dst = make_engine(target_url)
    if dst.dialect.name != "postgresql":
        raise SystemExit("target must be a PostgreSQL URL")

    anon = Anonymizer(os.getenv("ANON_SALT", "")) if anonymize else None
    print(f"[migrate] source : {source} (read-only)")
    print(f"[migrate] target : {masked(dst)}")
    print(f"[migrate] anonymize={'yes' if anon else 'no'} truncate={truncate} batch={batch_size}")

    init_db(dst)
    src_tables = set(inspect(src).get_table_names())
    tables = [t for t in Base.metadata.sorted_tables]
    extra = sorted(src_tables - {t.name for t in tables})
    if extra:
        print(f"[migrate] WARNING tables in SQLite without a model (not copied): {extra}")

    if truncate:
        names = ", ".join(f'"{t.name}"' for t in tables)
        with dst.begin() as c:
            c.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
        print("[migrate] target tables truncated")

    t0 = time.time()
    copied: dict[str, int] = {}
    conflicts: dict[str, int] = {}
    for table in tables:
        if table.name not in src_tables:
            copied[table.name] = 0
            continue
        src_cols = {c["name"] for c in inspect(src).get_columns(table.name)}
        cols = [c for c in table.c if c.name in src_cols]
        pk = list(table.primary_key.columns)
        pk_names = [c.name for c in pk]

        def key(r: dict, names: list[str] = pk_names) -> tuple:
            return tuple(r[n] for n in names)

        written = inserted = same = 0
        with src.connect() as sc:
            result = sc.execution_options(stream_results=True).execute(select(*cols))
            while True:
                chunk = result.fetchmany(batch_size)
                if not chunk:
                    break
                rows = [dict(r._mapping) for r in chunk]
                if anon:
                    rows = [anon.row(table.name, r) for r in rows]
                stmt = postgresql.insert(table).on_conflict_do_nothing().returning(*pk)
                with dst.begin() as dc:
                    new_keys = {tuple(r) for r in dc.execute(stmt, rows)}
                    inserted += len(new_keys)
                    clashes = [r for r in rows if key(r) not in new_keys]
                    if clashes:
                        # A row with this primary key already existed in the target.
                        # Accept it only if it is the same row (re-run); a different
                        # row (e.g. written by the app before the copy) is a mismatch,
                        # even though the row counts may still agree.
                        existing = [dict(t._mapping) for t in dc.execute(select(*cols).where(
                            tuple_(*pk).in_([key(r) for r in clashes])))]
                        found = {key(t): t for t in existing}
                        for r in clashes:
                            t = found.get(key(r))
                            if t is not None and all(normalize(t[k]) == normalize(v) for k, v in r.items()):
                                same += 1
                            else:
                                conflicts[table.name] = conflicts.get(table.name, 0) + 1
                written += len(rows)
        copied[table.name] = written
        bad = conflicts.get(table.name, 0)
        print(f"[migrate] {table.name:18} read {written:>8,}  inserted {inserted:>8,}  "
              f"already-identical {same:>8,}  conflicting {bad:>6,}")

    with dst.begin() as c:
        seqs = reset_sequences(c, Base.metadata)
    print(f"[migrate] sequences reset: {', '.join(seqs) or 'none'}")
    print(f"[migrate] copy time: {time.time() - t0:.1f}s")

    # ── verification ──
    failures = sum(conflicts.values())
    for name, n in conflicts.items():
        print(f"[verify] {name}: {n} source rows clash with DIFFERENT rows already in the target "
              "(stop the app before migrating, or re-run with --truncate)")
    print("\n[verify] table               sqlite   postgres  status")
    with src.connect() as sc, dst.connect() as dc:
        for table in tables:
            if table.name not in src_tables:
                n_src = 0
            else:
                n_src = sc.execute(text(f'SELECT COUNT(*) FROM "{table.name}"')).scalar()
            n_dst = dc.execute(text(f'SELECT COUNT(*) FROM "{table.name}"')).scalar()
            ok = n_src == n_dst
            failures += 0 if ok else 1
            print(f"[verify] {table.name:18} {n_src:>8,} {n_dst:>10,}  {'OK' if ok else 'MISMATCH'}")

        print("\n[verify] spot checks (min/max/sum of key columns)")
        for table in tables:
            if table.name not in src_tables:
                continue
            src_cols = {c["name"] for c in inspect(src).get_columns(table.name)}
            cols = [c for c in spot_columns(table) if c in src_cols]
            if anon and table.name == "users":
                cols = [c for c in cols if c != "telegram_id"]  # hashed on purpose
            if not cols:
                continue
            a = {k: normalize(v) for k, v in spot_values(sc, table, cols).items()}
            b = {k: normalize(v) for k, v in spot_values(dc, table, cols).items()}
            for k in a:
                ok = a[k] == b[k]
                failures += 0 if ok else 1
                if not ok or table.name in ("raw_messages", "parsed_accounts", "checkpoints"):
                    print(f"[verify] {table.name}.{k}: sqlite={a[k]} postgres={b[k]} "
                          f"{'OK' if ok else 'MISMATCH'}")

    if anon:
        print("\n[anonymize] rows changed per pattern (values not shown):")
        for k, v in anon.counts.items():
            print(f"[anonymize]   {k:11} {v:,}")

    print(f"\n[migrate] RESULT: {'PASS' if failures == 0 else f'FAIL ({failures} mismatches)'}")
    src.dispose()
    dst.dispose()
    return 0 if failures == 0 else 1


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Copy the SQLite database into PostgreSQL")
    p.add_argument("--source", required=True, type=Path, help="SQLite file (a .backup copy)")
    p.add_argument("--target", default=os.getenv("DATABASE_URL", ""),
                   help="PostgreSQL URL (default: $DATABASE_URL)")
    p.add_argument("--anonymize", action="store_true",
                   help="hash @handles, t.me/wa.me links, phone numbers and user fields")
    p.add_argument("--truncate", action="store_true", help="empty target tables first")
    p.add_argument("--batch-size", type=int, default=2000)
    a = p.parse_args()
    if not a.target:
        raise SystemExit("no target: pass --target or set DATABASE_URL")
    raise SystemExit(migrate(a.source, a.target, a.anonymize, a.truncate, a.batch_size))


if __name__ == "__main__":
    main()
