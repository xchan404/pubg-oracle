"""
PostgreSQL integration tests (marker: postgres).

Run only when TEST_DATABASE_URL points at a disposable Postgres database whose
name contains "test" (the tests drop and recreate all tables there):

    TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/pubg_test \
        pytest -m postgres -q
"""

import os
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import inspect, select, text

TEST_URL = os.getenv("TEST_DATABASE_URL", "")

pytestmark = [
    pytest.mark.postgres,
    pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL not set"),
]


@pytest.fixture(scope="module")
def pg_engine():
    import database.db as dbmod
    from database.models import Base

    eng = dbmod.make_engine(TEST_URL)
    if "test" not in (eng.url.database or ""):
        pytest.skip("refusing to drop tables: database name must contain 'test'")
    Base.metadata.drop_all(eng)
    dbmod.init_db(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture()
def use_pg(pg_engine, monkeypatch):
    from sqlalchemy.orm import sessionmaker

    import database.db as dbmod

    monkeypatch.setattr(dbmod, "engine", pg_engine)
    monkeypatch.setattr(dbmod, "SessionLocal", sessionmaker(bind=pg_engine))
    with pg_engine.begin() as c:
        c.execute(text("TRUNCATE raw_messages, checkpoints, parsed_accounts, ads "
                       "RESTART IDENTITY CASCADE"))
    return pg_engine


def test_backend_is_postgres_with_psycopg3(pg_engine):
    assert pg_engine.dialect.name == "postgresql"
    assert pg_engine.dialect.driver == "psycopg"


def test_schema_created_from_models(pg_engine):
    from database.models import Base

    tables = set(inspect(pg_engine).get_table_names())
    assert set(Base.metadata.tables) <= tables
    cols = {c["name"]: c for c in inspect(pg_engine).get_columns("ads")}
    assert str(cols["chat_id"]["type"]) == "BIGINT"


def test_init_db_is_idempotent(pg_engine):
    import database.db as dbmod

    dbmod.init_db(pg_engine)
    dbmod.init_db(pg_engine)


def test_checkpoint_upsert(use_pg):
    import database.db as dbmod

    dbmod.save_checkpoint(None, "chan", 10)
    dbmod.save_checkpoint(None, "chan", 25)
    assert dbmod.get_checkpoint(None, "chan") == 25
    with use_pg.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM checkpoints")).scalar() == 1


def test_save_message_bools_and_dedup(use_pg):
    import database.db as dbmod

    msg = {"message_id": 1, "channel_username": "c", "text": "t",
           "date": "2026-01-01T00:00:00+00:00", "has_photo": True, "is_grouped": True}
    assert dbmod.save_message(None, msg) is True
    assert dbmod.save_message(None, msg) is False


def test_big_telegram_chat_id(use_pg, monkeypatch):
    from sqlalchemy.orm import sessionmaker

    import database.ads as ads

    monkeypatch.setattr(ads, "SessionLocal", sessionmaker(bind=use_pg))
    kw = dict(raw_text="r", asked_price=1.0, fair_value=2.0, profit=1.0,
              segment="s", parsed_data={"a": 1})
    assert ads.save_ad(chat_id=-1001234567890, message_id=5, **kw) is True
    assert ads.save_ad(chat_id=-1001234567890, message_id=5, **kw) is False


def test_freshness_and_enrichment_on_postgres(use_pg):
    import database.db as dbmod
    from intelligence.freshness import get_freshness
    from intelligence.market_data import _load_db_enrichment

    now = datetime.now(UTC)
    for i, (ch, age) in enumerate([("a", 1), ("b", 2), ("a", 200)]):
        dbmod.save_message(None, {"message_id": i, "channel_username": ch, "text": "x",
                                  "date": (now - timedelta(hours=age)).isoformat()})
    out = get_freshness()
    assert out["status"] == "fresh"
    assert out["listings_total"] == 3
    assert out["listings_24h"] == 2
    assert out["channels_24h"] == 2
    df = _load_db_enrichment(use_pg)
    assert len(df) == 3


def test_repair_prices_transaction(use_pg):
    from scripts.repair_prices import find_suspicious

    with use_pg.begin() as c:
        c.execute(text("INSERT INTO parsed_accounts (channel_username, message_id, price_egp) "
                       "VALUES ('a', 1, 99999999)"))
    with use_pg.connect() as c:
        rows = find_suspicious(c)
    assert rows and rows[0][0] == "a"


def test_repair_prices_apply_to_db(use_pg):
    """apply_to_db on PostgreSQL: COALESCE(:usd, price_usd) with usd=None keeps the old value."""
    from scripts.repair_prices import apply_to_db

    with use_pg.begin() as c:
        c.execute(text("INSERT INTO parsed_accounts (channel_username, message_id, price_egp, price_usd) "
                       "VALUES ('r', 1, 99999999, 12.5), ('r', 2, 88888888, 7.0)"))
        apply_to_db(c, [(9999.0, None, "r", 1), (8888.0, 180.0, "r", 2)])
    with use_pg.connect() as c:
        got = c.execute(text("SELECT message_id, price_egp, price_usd FROM parsed_accounts "
                             "WHERE channel_username='r' ORDER BY message_id")).all()
    assert [tuple(r) for r in got] == [(1, 9999.0, 12.5), (2, 8888.0, 180.0)]


def test_concurrent_checkpoint_writers(use_pg, caplog):
    """Several threads upserting the same key: one row, and no error was logged
    (save_checkpoint swallows exceptions, so the log is the only place they show up)."""
    import logging
    from concurrent.futures import ThreadPoolExecutor

    import database.db as dbmod

    caplog.set_level(logging.ERROR, logger="pubg_scraper")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda n: dbmod.save_checkpoint(None, "hot", n), range(40)))
    with use_pg.connect() as c:
        n = c.execute(select(text("COUNT(*)")).select_from(text("checkpoints"))).scalar()
    assert n == 1
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_migration_detects_clashing_rows(use_pg, tmp_path):
    """Re-running the copy is fine; a different row already in the target under the
    same key (e.g. written by the app before the copy) makes the migration fail."""
    import sqlite3

    from scripts.migrate_sqlite_to_postgres import migrate

    src = tmp_path / "src.db"
    con = sqlite3.connect(src)
    con.execute("CREATE TABLE checkpoints (channel_username TEXT PRIMARY KEY, "
                "last_scraped_message_id INTEGER NOT NULL, updated_at TEXT NOT NULL)")
    con.execute("INSERT INTO checkpoints VALUES ('chan_a', 10, '2026-01-01T00:00:00')")
    con.commit()
    con.close()
    url = use_pg.url.render_as_string(hide_password=False)

    assert migrate(src, url) == 0          # first copy
    assert migrate(src, url) == 0          # identical re-run
    with use_pg.begin() as c:
        c.execute(text("UPDATE checkpoints SET last_scraped_message_id = 99 "
                       "WHERE channel_username = 'chan_a'"))
    assert migrate(src, url) == 1          # same key, different row
