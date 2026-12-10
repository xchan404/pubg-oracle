"""
Regression: the /market endpoints must not return 500 when the parsed dataset
CSV is absent (the deployed EC2 container has no data/parsed/ folder).
Reproduces the production state: CSV path points at a file that does not exist.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("API_ID", "1")
os.environ.setdefault("API_HASH", "test")

import pytest
from fastapi.testclient import TestClient

import api.main as api_main
import intelligence.market_data as market_data


@pytest.fixture
def client_without_dataset(tmp_path, monkeypatch):
    missing = tmp_path / "data" / "parsed" / "csv" / "all_parsed_accounts.csv"
    monkeypatch.setattr(market_data, "CSV_PATH", missing)
    monkeypatch.setattr(market_data, "CACHE_PATH", tmp_path / "market_enriched.parquet")
    monkeypatch.setattr(market_data, "_CACHE", None)
    monkeypatch.setattr(api_main, "_trends", api_main.MarketTrendsEngine(csv_path=str(missing)))
    monkeypatch.setattr(api_main, "_intel_cache", {})
    with TestClient(api_main.app, raise_server_exceptions=False) as c:
        yield c


def test_market_summary_without_dataset_is_not_500(client_without_dataset):
    r = client_without_dataset.get("/market/summary")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["dataset_available"] is False
    assert body["total_listings"] == 0
    assert body["priced_listings"] == 0


def test_channel_trust_without_dataset_is_not_500(client_without_dataset):
    r = client_without_dataset.get("/market/channels/trust")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["dataset_available"] is False
    assert body["channels"] == []


@pytest.mark.parametrize("path", ["/market/prices", "/market/items", "/market/reposts", "/market/item-index"])
def test_other_market_endpoints_without_dataset_say_503_not_500(client_without_dataset, path):
    r = client_without_dataset.get(path)
    assert r.status_code == 503, r.text
    assert r.json()["dataset_available"] is False
