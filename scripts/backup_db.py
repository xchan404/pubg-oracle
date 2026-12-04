"""
Database backup with rotation.

PostgreSQL (DATABASE_URL=postgresql...): runs `pg_dump --format=custom`
(compressed, restorable with pg_restore) into BACKUP_DIR, keeps the newest N,
and optionally uploads the dump to S3 (--s3, bucket from S3_BUCKET) with the
EC2 instance role / LabRole credentials picked up by boto3. No keys in code.

SQLite fallback (local dev only, DATABASE_URL unset): SQLite online backup API.

On EC2 the host-side wrapper scripts/backup_pg.sh is usually simpler: it runs
pg_dump inside the db container, so the host needs no Postgres client.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

BACKUP_DIR = Path(os.getenv("BACKUP_DIR", "backups"))
DEFAULT_KEEP = 7


def _resolve_backup_dir() -> Path:
    """Use BACKUP_DIR when writable; otherwise fall back to the temp dir."""
    global BACKUP_DIR
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        BACKUP_DIR = Path(tempfile.gettempdir()) / "pubg_backups"
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        print(f"[backup] falling back to {BACKUP_DIR}")
    return BACKUP_DIR


def _rotate(backup_dir: Path, pattern: str, keep: int) -> int:
    backups = sorted(backup_dir.glob(pattern))
    for old in backups[:-keep]:
        old.unlink()
    return len(backups[-keep:])


def libpq_url(url: str) -> str:
    """pg_dump understands postgresql://, not the SQLAlchemy driver suffix."""
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def pg_env(url: str) -> dict:
    """
    libpq environment for pg_dump/pg_restore. The password goes through the
    environment, not argv, so it never appears in `ps` output or logs.
    """
    from sqlalchemy.engine import make_url

    u = make_url(libpq_url(url))
    env = dict(os.environ)
    env.update({
        "PGHOST": u.host or "localhost",
        "PGPORT": str(u.port or 5432),
        "PGUSER": u.username or "",
        "PGDATABASE": u.database or "",
    })
    if u.password:
        env["PGPASSWORD"] = u.password
    return env


def backup_postgres(url: str, keep: int = DEFAULT_KEEP) -> Path:
    if not shutil.which("pg_dump"):
        raise RuntimeError("pg_dump not found; on EC2 use scripts/backup_pg.sh instead")
    backup_dir = _resolve_backup_dir()
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    target = backup_dir / f"pubg_oracle_{stamp}.dump"
    subprocess.run(
        ["pg_dump", "--format=custom", "--compress=6", "--no-owner", "--file", str(target)],
        check=True, env=pg_env(url),
    )
    kept = _rotate(backup_dir, "pubg_oracle_*.dump", keep)
    print(f"[backup] {target} ({target.stat().st_size / 1e6:.2f} MB), {kept} kept")
    return target


def backup_sqlite(db_path: Path, keep: int = DEFAULT_KEEP) -> Path:
    import sqlite3

    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    backup_dir = _resolve_backup_dir()
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    target = backup_dir / f"pubg_accounts_{stamp}.db"
    src = sqlite3.connect(str(db_path))
    try:
        dst = sqlite3.connect(str(target))
        try:
            src.backup(dst)  # online backup: consistent even during writes
        finally:
            dst.close()
    finally:
        src.close()
    kept = _rotate(backup_dir, "pubg_accounts_*.db", keep)
    print(f"[backup] {target} ({target.stat().st_size / 1e6:.1f} MB), {kept} kept")
    return target


def upload_to_s3(path: Path, bucket: str, prefix: str = "backups/postgres/") -> str:
    import boto3

    key = f"{prefix}{path.name}"
    boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1")).upload_file(
        str(path), bucket, key
    )
    print(f"[backup] uploaded s3://{bucket}/{key}")
    return key


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Back up the application database")
    parser.add_argument("--keep", type=int, default=DEFAULT_KEEP)
    parser.add_argument("--s3", action="store_true", help="upload the dump to S3_BUCKET")
    parser.add_argument("--sqlite-db", default="data/raw/sqlite/pubg_accounts.db",
                        help="SQLite file, used only when DATABASE_URL is unset")
    args = parser.parse_args()

    url = os.getenv("DATABASE_URL", "")
    if url.startswith("postgres"):
        out = backup_postgres(url, keep=args.keep)
    else:
        out = backup_sqlite(Path(args.sqlite_db), keep=args.keep)

    if args.s3:
        bucket = os.getenv("S3_BUCKET")
        if not bucket:
            raise SystemExit("S3_BUCKET is not set")
        upload_to_s3(out, bucket)
