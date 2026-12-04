"""
Database Manager (SQLAlchemy)

Production backend: PostgreSQL, selected with DATABASE_URL
(e.g. postgresql+psycopg://user:pass@db:5432/pubg_oracle).
Fallback when DATABASE_URL is unset: the local SQLite file at config.DB_PATH,
used for unit tests and local development only.

All application code goes through `engine` / `SessionLocal` from this module;
no other module opens its own database connection.
"""

import logging
import os
from datetime import datetime
from typing import Any

from sqlalchemy import create_engine, event, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL, DB_PATH
from database.models import Base, Checkpoint, RawMessage

logger = logging.getLogger("pubg_scraper")


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def normalize_url(url: str) -> str:
    """Use the psycopg (v3) driver for plain postgres URLs."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def make_engine(url: str | None = None) -> Engine:
    """
    Builds the engine for DATABASE_URL (or the SQLite fallback).

    PostgreSQL: a small pool per process. api, bot and scheduler each hold
    their own pool, so the total is about 3 x (pool_size + max_overflow)
    connections, well below Postgres' default max_connections=100 and light
    enough for a t3.micro. pool_pre_ping drops connections that died while
    the db container restarted.
    """
    resolved = normalize_url(url) if url else f"sqlite:///{DB_PATH}"

    if resolved.startswith("sqlite"):
        eng = create_engine(
            resolved,
            connect_args={"check_same_thread": False, "timeout": 30},
        )

        @event.listens_for(eng, "connect")
        def _sqlite_pragmas(dbapi_conn, _record):  # pragma: no cover - trivial
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA busy_timeout=30000")
            cur.close()

        return eng

    return create_engine(
        resolved,
        # Shows up in pg_stat_activity, so each container's connections are visible.
        connect_args={"application_name": os.getenv("DB_APP_NAME", "pubg-oracle")},
        pool_pre_ping=True,
        pool_size=_int_env("DB_POOL_SIZE", 3),
        max_overflow=_int_env("DB_MAX_OVERFLOW", 2),
        pool_recycle=_int_env("DB_POOL_RECYCLE", 1800),
        pool_timeout=30,
    )


engine = make_engine(DATABASE_URL)
SQLALCHEMY_DATABASE_URL = engine.url.render_as_string(hide_password=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def backend_name(bind: Engine | None = None) -> str:
    """'postgresql' or 'sqlite'."""
    return (bind or engine).dialect.name


def upsert(conn, table, values: dict[str, Any], index_elements: list[str],
           update_columns: list[str] | None = None, do_nothing: bool = False,
           returning: list[str] | None = None):
    """
    Portable INSERT ... ON CONFLICT for PostgreSQL and SQLite.

    `conn` is a SQLAlchemy Connection or Session. Replaces SQLite-only
    `INSERT OR REPLACE` / `INSERT OR IGNORE`. The statement is atomic, so
    several processes writing the same key cannot create duplicates.

    Use `returning` to learn whether a row was written: psycopg 3 reports
    rowcount -1 for INSERT ... ON CONFLICT, so rowcount is not reliable.
    """
    table = getattr(table, "__table__", table)
    dialect = conn.get_bind().dialect.name if hasattr(conn, "get_bind") else conn.dialect.name
    stmt: Any
    if dialect == "postgresql":
        stmt = postgresql.insert(table).values(**values)
    elif dialect == "sqlite":
        stmt = sqlite.insert(table).values(**values)
    else:  # pragma: no cover - only the two supported backends
        raise NotImplementedError(f"upsert not supported for {dialect}")

    if do_nothing:
        stmt = stmt.on_conflict_do_nothing(index_elements=index_elements)
    else:
        cols = update_columns or [c for c in values if c not in index_elements]
        stmt = stmt.on_conflict_do_update(
            index_elements=index_elements,
            set_={c: stmt.excluded[c] for c in cols},
        )
    if returning:
        stmt = stmt.returning(*[table.c[c] for c in returning])
    return conn.execute(stmt)


def _ensure_legacy_indexes(bind: Engine) -> None:
    """
    Older SQLite files predate the parsed_accounts unique constraint. Add the
    index defensively (no-op where create_all already made it). If historical
    duplicates exist, log and continue.
    """
    try:
        with bind.begin() as conn:
            conn.exec_driver_sql(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_parsed_channel_message "
                "ON parsed_accounts (channel_username, message_id)"
            )
    except Exception as idx_err:
        logger.warning(f"Could not create parsed_accounts unique index: {idx_err}")


def init_db(bind: Engine | None = None):
    """
    Creates all tables from the SQLAlchemy models (idempotent: create_all
    skips existing tables). Safe to call from several processes at startup.
    """
    bind = bind or engine
    try:
        Base.metadata.create_all(bind=bind)
        _ensure_legacy_indexes(bind)
        logger.info("Database initialized (%s).", backend_name(bind))
    except Exception as e:
        # Two containers can race on first startup; the loser sees
        # "already exists". Re-check before reporting an error.
        try:
            Base.metadata.create_all(bind=bind)
            logger.info("Database initialized after retry (%s).", backend_name(bind))
        except Exception:
            logger.error(f"Error initializing DB: {e}")


def get_db():
    """
    Dependency to get a DB session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Compatibility layer for the scraper (conn arguments are accepted but unused) ---

def get_connection():
    """Returns a SQLAlchemy connection; callers only use .close()."""
    return engine.connect()


def save_message(conn, msg: dict) -> bool:
    """Saves a raw message. True if it was new, False if it already existed."""
    values = {
        "message_id": int(msg["message_id"]),
        "channel_username": msg["channel_username"],
        "text": msg["text"],
        "date": msg["date"],
        # Postgres rejects Python bools in INTEGER columns; SQLite accepted them.
        "views": int(msg.get("views") or 0),
        "forwards": int(msg.get("forwards") or 0),
        "has_photo": int(bool(msg.get("has_photo", 0))),
        "photo_path": msg.get("photo_path"),
        "is_grouped": int(bool(msg.get("is_grouped", 0))),
        "scraped_at": datetime.now().isoformat(),
    }
    try:
        with engine.begin() as c:
            result = upsert(c, RawMessage, values,
                            index_elements=["channel_username", "message_id"],
                            do_nothing=True, returning=["message_id"])
            return result.first() is not None
    except Exception as e:
        logger.error(f"Error saving message: {e}")
        return False


def get_all_messages_for_channel(conn, channel_username: str) -> list[dict]:
    """All stored raw messages for one channel, oldest first."""
    with SessionLocal() as db:
        rows = db.scalars(
            select(RawMessage)
            .where(RawMessage.channel_username == channel_username)
            .order_by(RawMessage.message_id)
        ).all()
        cols = [c.name for c in RawMessage.__table__.columns]
        return [{c: getattr(r, c) for c in cols} for r in rows]


def save_checkpoint(conn, channel_username: str, last_message_id: int):
    try:
        with engine.begin() as c:
            upsert(c, Checkpoint, {
                "channel_username": channel_username,
                "last_scraped_message_id": int(last_message_id),
                "updated_at": datetime.now().isoformat(),
            }, index_elements=["channel_username"])
    except Exception as e:
        logger.error(f"Error saving checkpoint: {e}")


def get_checkpoint(conn, channel_username: str) -> int:
    try:
        with engine.connect() as c:
            value = c.execute(
                select(Checkpoint.last_scraped_message_id)
                .where(Checkpoint.channel_username == channel_username)
            ).scalar()
        return int(value or 0)
    except Exception:
        return 0
