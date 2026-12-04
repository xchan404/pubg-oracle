"""
Database backend selection and portable upsert (Postgres migration).

These run on SQLite so the default suite needs no database server;
tests/test_postgres_integration.py repeats the critical paths on PostgreSQL.
"""

import pytest
from sqlalchemy import create_engine, select

import database.db as dbmod
from database.models import Base, Checkpoint, RawMessage, SnipedAd


@pytest.fixture()
def sqlite_engine(tmp_path, monkeypatch):
    eng = dbmod.make_engine(f"sqlite:///{tmp_path / 't.db'}")
    Base.metadata.create_all(eng)
    monkeypatch.setattr(dbmod, "engine", eng)
    return eng


class TestEngineSelection:
    def test_no_url_falls_back_to_sqlite_file(self):
        eng = dbmod.make_engine(None)
        assert eng.dialect.name == "sqlite"
        assert str(eng.url).endswith("pubg_accounts.db")

    @pytest.mark.parametrize("url", [
        "postgresql://u:p@db:5432/x",
        "postgres://u:p@db:5432/x",
        "postgresql+psycopg://u:p@db:5432/x",
    ])
    def test_postgres_urls_use_psycopg3_with_small_pool(self, url, monkeypatch):
        monkeypatch.delenv("DB_POOL_SIZE", raising=False)
        monkeypatch.delenv("DB_MAX_OVERFLOW", raising=False)
        eng = dbmod.make_engine(url)  # no connection is opened here
        assert eng.dialect.name == "postgresql"
        assert eng.dialect.driver == "psycopg"
        assert eng.pool.size() == 3
        assert eng.pool._max_overflow == 2
        assert eng.pool._pre_ping is True

    def test_pool_size_from_env(self, monkeypatch):
        monkeypatch.setenv("DB_POOL_SIZE", "5")
        monkeypatch.setenv("DB_MAX_OVERFLOW", "0")
        eng = dbmod.make_engine("postgresql://u:p@db/x")
        assert eng.pool.size() == 5
        assert eng.pool._max_overflow == 0

    def test_rendered_url_hides_password(self):
        eng = dbmod.make_engine("postgresql://u:supersecret@db/x")
        assert "supersecret" not in eng.url.render_as_string(hide_password=True)


class TestUpsert:
    def test_insert_then_update(self, sqlite_engine):
        with sqlite_engine.begin() as c:
            dbmod.upsert(c, Checkpoint, {"channel_username": "a",
                                         "last_scraped_message_id": 1,
                                         "updated_at": "t1"},
                         index_elements=["channel_username"])
            dbmod.upsert(c, Checkpoint, {"channel_username": "a",
                                         "last_scraped_message_id": 9,
                                         "updated_at": "t2"},
                         index_elements=["channel_username"])
        with sqlite_engine.connect() as c:
            rows = c.execute(select(Checkpoint.__table__)).all()
        assert len(rows) == 1
        assert rows[0].last_scraped_message_id == 9
        assert rows[0].updated_at == "t2"

    def test_do_nothing_keeps_first_row(self, sqlite_engine):
        base = {"channel_username": "c", "message_id": 1, "text": "first"}
        with sqlite_engine.begin() as c:
            r1 = dbmod.upsert(c, RawMessage, base,
                              index_elements=["channel_username", "message_id"],
                              do_nothing=True, returning=["message_id"]).first()
            r2 = dbmod.upsert(c, RawMessage, {**base, "text": "second"},
                              index_elements=["channel_username", "message_id"],
                              do_nothing=True, returning=["message_id"]).first()
        assert r1 is not None
        assert r2 is None
        with sqlite_engine.connect() as c:
            assert c.execute(select(RawMessage.text)).scalar() == "first"


class TestScraperCompat:
    def test_checkpoint_roundtrip(self, sqlite_engine):
        assert dbmod.get_checkpoint(None, "chan") == 0
        dbmod.save_checkpoint(None, "chan", 42)
        dbmod.save_checkpoint(None, "chan", 50)
        assert dbmod.get_checkpoint(None, "chan") == 50

    def test_save_message_dedup_and_bool_cast(self, sqlite_engine, monkeypatch):
        msg = {"message_id": 7, "channel_username": "chan", "text": "x",
               "date": "2026-01-01T00:00:00+00:00", "has_photo": True,
               "is_grouped": False, "views": None}
        assert dbmod.save_message(None, msg) is True
        assert dbmod.save_message(None, msg) is False
        with sqlite_engine.connect() as c:
            row = c.execute(select(RawMessage.__table__)).one()
        assert row.has_photo == 1 and row.is_grouped == 0 and row.views == 0

    def test_get_all_messages_for_channel(self, sqlite_engine, monkeypatch):
        from sqlalchemy.orm import sessionmaker
        monkeypatch.setattr(dbmod, "SessionLocal", sessionmaker(bind=sqlite_engine))
        for mid in (3, 1, 2):
            dbmod.save_message(None, {"message_id": mid, "channel_username": "c",
                                      "text": str(mid), "date": "d"})
        rows = dbmod.get_all_messages_for_channel(None, "c")
        assert [r["message_id"] for r in rows] == [1, 2, 3]

    def test_get_connection_is_closeable(self, sqlite_engine):
        conn = dbmod.get_connection()
        conn.close()


def test_chat_id_column_is_64_bit():
    assert SnipedAd.__table__.c.chat_id.type.__class__.__name__ == "BigInteger"


def test_init_db_idempotent(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path / 'i.db'}")
    dbmod.init_db(eng)
    dbmod.init_db(eng)
    from sqlalchemy import inspect
    assert "checkpoints" in inspect(eng).get_table_names()


class TestAnonymizer:
    """Synthetic values only."""

    def _anon(self):
        from scripts.migrate_sqlite_to_postgres import Anonymizer
        return Anonymizer("unit-test-salt")

    def test_scrubs_handles_links_phones(self):
        a = self._anon()
        src = ("حساب للبيع @Fake_Seller99 او t.me/fake_seller99 "
               "واتساب wa.me/201000000000 رقم 01012345678 او ٠١٠١٢٣٤٥٦٧٨ السعر 9500")
        out = a.scrub_text(src)
        assert "Fake_Seller99" not in out and "fake_seller99" not in out
        assert "01012345678" not in out and "٠١٠١٢٣٤٥٦٧٨" not in out
        assert "wa.me/2010" not in out
        assert "9500" in out          # prices untouched
        assert "@user_" in out and "<phone_" in out

    def test_handle_glued_to_arabic_and_private_links(self):
        a = self._anon()
        out = a.scrub_text("كلم@fake9999 https://t.me/c/1234567890/4321 mail x@example.com")
        assert "fake9999" not in out and "@user_" in out
        assert "1234567890" not in out and "t.me/c/private_" in out
        assert "x@example.com" in out  # e-mail domain is not a handle

    def test_prices_are_not_phones_and_spaces_kept(self):
        a = self._anon()
        assert a.scrub_text("price 120000000 EGP") == "price 120000000 EGP"
        assert a.scrub_text("السعر 1500000000") == "السعر 1500000000"
        out = a.scrub_text("call 01012345678 now or +20 1012345678 or 00201012345678")
        assert out.startswith("call <phone_") and "1012345678" not in out and out.count("<phone_") == 3

    def test_telegram_me_invite_is_hashed(self):
        out = self._anon().scrub_text("https://telegram.me/joinchat/AbCdEfGh12")
        assert "AbCdEfGh12" not in out and "t.me/+invite_" in out

    def test_deterministic_per_salt(self):
        a, b = self._anon(), self._anon()
        assert a.scrub_text("@SomeOne_1") == b.scrub_text("@someone_1")

    def test_user_row_fields(self):
        a = self._anon()
        row = a.row("users", {"username": "fake", "first_name": "Fake",
                              "telegram_id": 123456})
        assert row["username"].startswith("user_")
        assert row["first_name"].startswith("name_")
        assert row["telegram_id"] != 123456 and len(str(row["telegram_id"])) == 15

    def test_requires_salt(self):
        from scripts.migrate_sqlite_to_postgres import Anonymizer
        with pytest.raises(SystemExit):
            Anonymizer("")
