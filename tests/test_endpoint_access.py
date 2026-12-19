"""
Access control added in the final cleanup:
- POST /evaluate is no longer anonymous (internal token, admin token or Telegram sign-in),
  unless the deployment sets EVALUATE_PUBLIC=true; public calls never write to the dataset.
- GET /media/{key} only signs keys under media/ (backups/exports/models must stay private).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("API_ID", "1")
os.environ.setdefault("API_HASH", "test")

import pytest
from fastapi.testclient import TestClient

from api.main import app

BODY = {"text": "level 77 glacier m416 max mummy mclaren", "asking_price": 18500}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("INTERNAL_TOKEN", "unit-internal-token")
    monkeypatch.setenv("ADMIN_DASHBOARD_TOKEN", "unit-admin-token")
    monkeypatch.delenv("DASHBOARD_DEV_LOGIN", raising=False)
    monkeypatch.delenv("EVALUATE_PUBLIC", raising=False)
    with TestClient(app) as c:
        yield c


def test_evaluate_rejects_anonymous_callers(client):
    r = client.post("/evaluate", json=BODY)
    assert r.status_code == 401


def test_evaluate_rejects_wrong_tokens_and_forged_telegram_data(client):
    assert client.post("/evaluate", json=BODY, headers={"X-Internal-Token": "wrong"}).status_code == 401
    assert client.post("/evaluate", json=BODY, headers={"X-Admin-Token": "wrong"}).status_code == 401
    forged = "user=%7B%22id%22%3A1%7D&hash=deadbeef"
    assert client.post("/evaluate", json=BODY, headers={"X-Telegram-Init-Data": forged}).status_code == 401


@pytest.mark.parametrize("value", ["", "false", "1", "yes"])
def test_evaluate_stays_closed_unless_flag_is_exactly_true(client, monkeypatch, value):
    monkeypatch.setenv("EVALUATE_PUBLIC", value)
    assert client.post("/evaluate", json=BODY).status_code == 401


def test_public_evaluate_passes_auth_and_does_not_write_dataset(client, monkeypatch):
    import api.main as main

    writes = []
    monkeypatch.setattr(main, "save_evaluated_account_to_dataset", lambda f: writes.append(f))
    monkeypatch.setenv("EVALUATE_PUBLIC", "true")
    r = client.post("/evaluate", json=BODY)
    assert r.status_code in (200, 503), r.text
    assert writes == []


@pytest.mark.parametrize("header", [{"X-Internal-Token": "unit-internal-token"},
                                    {"X-Admin-Token": "unit-admin-token"}])
def test_evaluate_accepts_service_and_admin_tokens(client, header):
    r = client.post("/evaluate", json=BODY, headers=header)
    # 200 with the trained models present, 503 if the pricing model is not loaded:
    # either way the caller got past authentication.
    assert r.status_code in (200, 503), r.text


@pytest.mark.parametrize("key", ["backups/postgres/x.dump", "exports/all_parsed_accounts.csv",
                                 "models/pubg_pricer_xgb.pkl", "media/../backups/x.dump"])
def test_media_refuses_non_media_keys(client, key):
    r = client.get(f"/media/{key}")
    assert r.status_code == 403
