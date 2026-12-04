"""
Price Repair (Week 1 data quality)
Re-parses listings whose stored price is implausible after the parser fix
for redundant "الف" suffixes ("السعر: 84500 الف ج" -> 84,500 not 84.5M).

Updates both storage layers:
  - the application database via DATABASE_URL (parsed_accounts.price_egp/price_usd)
  - data/parsed/csv/all_parsed_accounts.csv (training source)

Usage:
    python scripts/repair_prices.py            # dry run, prints what would change
    python scripts/repair_prices.py --apply    # writes changes
"""

import argparse
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd  # noqa: E402
from sqlalchemy import text as sql  # noqa: E402

from parser.regex_parser import extract_prices  # noqa: E402
from parser.text_cleaner import clean_text  # noqa: E402

CSV_PATH = PROJECT_ROOT / "data" / "parsed" / "csv" / "all_parsed_accounts.csv"
MARKET_CACHE = PROJECT_ROOT / "data" / "analytics" / "market_enriched.parquet"

SUSPICIOUS_MAX = 500_000
SUSPICIOUS_MIN = 100


def find_suspicious(conn) -> list[tuple]:
    cur = conn.execute(sql(
        """
        SELECT p.channel_username, p.message_id, p.price_egp, r.text
        FROM parsed_accounts p
        LEFT JOIN raw_messages r
          ON r.channel_username = p.channel_username
         AND r.message_id = p.message_id
        WHERE p.price_egp IS NOT NULL
          AND (p.price_egp > :max_p OR p.price_egp < :min_p)
        ORDER BY p.price_egp DESC
        """),
        {"max_p": SUSPICIOUS_MAX, "min_p": SUSPICIOUS_MIN},
    )
    return [tuple(r) for r in cur.fetchall()]


def build_changes(rows: list[tuple]) -> tuple[list[tuple], dict[str, Any]]:
    changes: list[tuple] = []
    stats: dict[str, Any] = {
        "suspicious": len(rows),
        "repaired": 0,
        "dropped": 0,
        "unchanged": 0,
        "missing_text": 0,
        "repaired_examples": [],
    }
    for channel, message_id, old_price, text in rows:
        if not text:
            stats["missing_text"] += 1
            continue
        new_egp, new_usd = extract_prices(clean_text(text))
        if new_egp is None:
            changes.append((None, new_usd, channel, message_id))
            stats["dropped"] += 1
            continue
        if new_egp == old_price:
            stats["unchanged"] += 1
            continue
        changes.append((new_egp, new_usd, channel, message_id))
        stats["repaired"] += 1
        if len(stats["repaired_examples"]) < 10:
            stats["repaired_examples"].append(
                {"channel": channel, "message_id": message_id,
                 "old": old_price, "new": new_egp}
            )
    return changes, stats


def apply_to_db(conn, changes: list[tuple]) -> None:
    """Runs inside the caller's transaction (engine.begin())."""
    if not changes:
        return
    conn.execute(
        sql("""
        UPDATE parsed_accounts
        SET price_egp = :egp, price_usd = COALESCE(:usd, price_usd)
        WHERE channel_username = :ch AND message_id = :mid
        """),
        [{"egp": egp, "usd": usd, "ch": ch, "mid": mid} for egp, usd, ch, mid in changes],
    )


def apply_to_csv(changes: list[tuple]) -> int:
    if not CSV_PATH.exists():
        return 0
    df = pd.read_csv(CSV_PATH, low_memory=False)
    if "channel_username" not in df.columns or "message_id" not in df.columns:
        return 0

    lookup = {(ch, int(mid)): (egp, usd) for egp, usd, ch, mid in changes}
    mask = [
        (str(ch), int(mid)) in lookup
        for ch, mid in zip(df["channel_username"], df["message_id"], strict=False)
    ]
    if not any(mask):
        return 0

    idx = df.index[mask]
    for i in idx:
        egp, usd = lookup[(str(df.at[i, "channel_username"]), int(df.at[i, "message_id"]))]
        df.at[i, "price_egp"] = egp
        if usd is not None:
            df.at[i, "price_usd"] = usd

    backup = Path(tempfile.gettempdir()) / "opencode" / (CSV_PATH.stem + ".pre_price_repair.csv")
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(CSV_PATH, backup)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    return int(len(idx))


def repair_in_transaction(engine) -> tuple[list[tuple], dict]:
    """
    Finds and fixes suspicious prices in one database transaction: either
    every change is committed or none is (replaces the old SQLite copy/swap).
    """
    with engine.begin() as conn:
        rows = find_suspicious(conn)
        changes, stats = build_changes(rows)
        apply_to_db(conn, changes)
    return changes, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Repair implausible parsed prices")
    parser.add_argument("--apply", action="store_true", help="write changes")
    args = parser.parse_args()

    from database.db import engine

    if args.apply:
        changes, stats = repair_in_transaction(engine)
    else:
        with engine.connect() as conn:
            rows = find_suspicious(conn)
            changes, stats = build_changes(rows)

    print(f"[repair] suspicious rows: {stats['suspicious']:,}")
    print(f"[repair] repaired: {stats['repaired']:,} | "
          f"dropped: {stats['dropped']:,} | unchanged: {stats['unchanged']:,} | "
          f"missing text: {stats['missing_text']:,}")
    for ex in stats["repaired_examples"]:
        print(f"   {ex['channel']}#{ex['message_id']}: "
              f"{ex['old']:,.0f} -> {ex['new']:,.0f} EGP")

    if not args.apply:
        print("\n[dry-run] pass --apply to write changes")
        return

    csv_rows = apply_to_csv(changes)
    if MARKET_CACHE.exists():
        MARKET_CACHE.unlink()
        print("[repair] market cache invalidated (will rebuild on next query)")
    print(f"[repair] DB updated: {len(changes):,} rows | CSV updated: {csv_rows:,} rows")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
