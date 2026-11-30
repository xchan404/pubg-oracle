"""
Unit & integration tests for the Bonus Part 2 extension:
  - MCP Streamable HTTP server Bearer authentication (401 missing/wrong token)
  - Role enforcement (read token blocked from write tools)
  - Per-user scoping & ownership isolation (user A cannot read/modify user B rules)
  - Server-side input validation (lengths, ranges, types, patterns)
  - tools/list schema & readOnlyHint annotations (>= 3 tools)
  - Token generator script (SHA-256 hash storage, no raw token persisted)
  - Audit log hygiene (logs user_id/tool/status/duration, never raw token)
  - In-app AI agent loop (runtime MCP discovery + multi-step chained calls + prompt-injection truncation)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import socket
import sys
import threading
import time

import httpx
import httpx2
import pytest
import uvicorn
from fastapi import FastAPI
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.llm import TurnResult, ToolCallRequest
from agent.mcp_client import StreamableMCPClient
from agent.runner import MAX_TOOL_RESULT_CHARS, SYSTEM_PROMPT, run_agent_task, truncate_tool_output
from api.user_rules import router as user_rules_router
from database.db import get_db
from database.models import Base
from mcp_server.api_client import OracleApiClient
from mcp_server.server import create_app
from scripts.create_mcp_token import create_token_record

TOKEN_ALICE_WRITE = "alice-secret-write-token"
TOKEN_ALICE_READ = "alice-secret-read-token"
TOKEN_BOB_WRITE = "bob-secret-write-token"


def _token_entries() -> list[dict[str, str]]:
    return [
        {
            "token_hash": hashlib.sha256(TOKEN_ALICE_WRITE.encode()).hexdigest(),
            "user_id": "alice",
            "role": "write",
            "label": "alice-write",
        },
        {
            "token_hash": hashlib.sha256(TOKEN_ALICE_READ.encode()).hexdigest(),
            "user_id": "alice",
            "role": "read",
            "label": "alice-read",
        },
        {
            "token_hash": hashlib.sha256(TOKEN_BOB_WRITE.encode()).hexdigest(),
            "user_id": "bob",
            "role": "write",
            "label": "bob-write",
        },
    ]


@pytest.fixture()
def isolated_backend_app(monkeypatch):
    """Creates an isolated FastAPI backend with an in-memory SQLite DB."""
    monkeypatch.setenv("INTERNAL_TOKEN", "internal-test-secret")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    app = FastAPI()
    app.include_router(user_rules_router)

    @app.post("/evaluate")
    def fake_evaluate(payload: dict):
        return {
            "fair_value_egp": 7500.0,
            "price_range": "6375 - 8625 EGP",
            "asking_price": payload.get("asking_price"),
            "segment": "Economy/Mid-Tier (<15k)",
            "deal_verdict": "GREAT_DEAL",
            "security": {"trust_score": 85, "risk_level": "LOW"},
        }

    @app.get("/market/summary")
    def fake_market_summary():
        return {"total_listings": 42, "avg_price_egp": 6200}

    @app.get("/market/item-index/{item_id}")
    def fake_item_index(item_id: str):
        return {"item_id": item_id, "uplift_egp": 2500}

    @app.get("/deals/recent")
    def fake_recent_deals(limit: int = 20):
        return {"deals": [{"chat_title": f"deal-{i}", "fair_value": 5000} for i in range(limit)]}

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield app
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.fixture()
def live_mcp_url(isolated_backend_app, monkeypatch):
    """Starts the real MCP Streamable HTTP server on an ephemeral localhost port."""
    monkeypatch.setenv("MCP_TOKENS_JSON", json.dumps(_token_entries()))
    monkeypatch.setenv("INTERNAL_TOKEN", "internal-test-secret")

    api_client = OracleApiClient(
        base_url="http://api.test",
        internal_token="internal-test-secret",
        transport=httpx.ASGITransport(app=isolated_backend_app),
    )
    mcp_asgi = create_app(api_client=api_client)

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    server = uvicorn.Server(uvicorn.Config(mcp_asgi, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 5.0
    while not server.started and time.time() < deadline:
        time.sleep(0.02)

    try:
        yield f"http://127.0.0.1:{port}/mcp", f"http://127.0.0.1:{port}/healthz"
    finally:
        server.should_exit = True
        thread.join(timeout=3)


class TestMCPAuthentication:
    def test_missing_token_returns_401(self, live_mcp_url):
        mcp_url, health_url = live_mcp_url
        r_health = httpx.get(health_url, timeout=5.0)
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        r = httpx.post(mcp_url, json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}, timeout=5.0)
        assert r.status_code == 401
        assert r.json()["error"] == "unauthorized"

    def test_wrong_token_returns_401(self, live_mcp_url):
        mcp_url, _ = live_mcp_url
        r = httpx.post(
            mcp_url,
            headers={"Authorization": "Bearer totally-wrong-token"},
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            timeout=5.0,
        )
        assert r.status_code == 401
        assert r.json()["error"] == "unauthorized"

    def test_create_mcp_token_stores_only_sha256_hash(self, tmp_path):
        store = tmp_path / "mcp_tokens.json"
        raw_token, record, _ = create_token_record(
            user_id="charlie",
            role="write",
            label="unit-test",
            store_path=store,
            write_file=True,
        )
        assert len(raw_token) >= 32
        saved_text = store.read_text(encoding="utf-8")
        assert raw_token not in saved_text
        assert record["token_hash"] == hashlib.sha256(raw_token.encode()).hexdigest()


class TestMCPToolsAndSecurity:
    def test_tools_list_and_annotations(self, live_mcp_url):
        mcp_url, _ = live_mcp_url

        async def _check():
            client = StreamableMCPClient(mcp_url, TOKEN_ALICE_READ)
            async with client.connect():
                tools = await client.list_tools()
            return tools

        tools = asyncio.run(_check())
        assert len(tools) >= 3
        by_name = {t.name: t for t in tools}
        assert {"evaluate_listing", "get_market_summary", "get_item_price", "list_recent_deals", "list_my_alert_rules", "set_alert_rule"} <= set(by_name)
        assert by_name["evaluate_listing"].annotations.read_only_hint is True
        assert by_name["set_alert_rule"].annotations.read_only_hint is False
        # Model must never be able to pass user_id to override token scoping
        list_schema = getattr(by_name["list_my_alert_rules"], "input_schema", None) or by_name["list_my_alert_rules"].inputSchema
        set_schema = getattr(by_name["set_alert_rule"], "input_schema", None) or by_name["set_alert_rule"].inputSchema
        assert "user_id" not in (list_schema.get("properties") or {})
        assert "user_id" not in (set_schema.get("properties") or {})

    def test_read_token_cannot_call_write_tool(self, live_mcp_url):
        mcp_url, _ = live_mcp_url

        async def _check():
            client = StreamableMCPClient(mcp_url, TOKEN_ALICE_READ)
            async with client.connect():
                is_err, out = await client.call_tool(
                    "set_alert_rule",
                    {"name": "Sneaky", "max_price_egp": 5000},
                )
                return is_err, out

        is_err, out = asyncio.run(_check())
        assert is_err is True
        assert "write" in out.lower() or "forbidden" in out.lower()

    def test_user_isolation_and_ownership(self, live_mcp_url):
        mcp_url, _ = live_mcp_url

        async def _run():
            # Alice creates a rule
            alice = StreamableMCPClient(mcp_url, TOKEN_ALICE_WRITE)
            async with alice.connect():
                err_create, create_out = await alice.call_tool(
                    "set_alert_rule",
                    {"name": "Alice Glacier", "item_keyword": "glacier", "max_price_egp": 7000},
                )
                assert err_create is False
                created = json.loads(create_out)
                alice_rule_id = created["rule"]["id"]

                err_list_a, list_a_out = await alice.call_tool("list_my_alert_rules", {})
                assert err_list_a is False
                assert json.loads(list_a_out)["count"] == 1

            # Bob cannot see Alice's rules and cannot update or delete Alice's rule_id
            bob = StreamableMCPClient(mcp_url, TOKEN_BOB_WRITE)
            async with bob.connect():
                err_list_b, list_b_out = await bob.call_tool("list_my_alert_rules", {})
                assert err_list_b is False
                assert json.loads(list_b_out)["count"] == 0

                err_hijack, hijack_out = await bob.call_tool(
                    "set_alert_rule",
                    {"rule_id": alice_rule_id, "name": "Hijacked", "max_price_egp": 99999},
                )
                assert err_hijack is True
                assert "404" in hijack_out or "not found" in hijack_out.lower()

                err_del, _ = await bob.call_tool("delete_alert_rule", {"rule_id": alice_rule_id})
                assert err_del is True

        asyncio.run(_run())

    def test_input_validation_errors(self, live_mcp_url):
        mcp_url, _ = live_mcp_url

        async def _run():
            alice = StreamableMCPClient(mcp_url, TOKEN_ALICE_WRITE)
            async with alice.connect():
                err1, _ = await alice.call_tool("evaluate_listing", {"text": "   "})
                err2, _ = await alice.call_tool("evaluate_listing", {"text": "x" * 5001})
                err3, _ = await alice.call_tool("list_recent_deals", {"limit": 99})
                err4, _ = await alice.call_tool("get_item_price", {"item_id": "../etc/passwd"})
                err5, _ = await alice.call_tool("set_alert_rule", {"name": "bad", "max_price_egp": -5})
                return err1, err2, err3, err4, err5

        results = asyncio.run(_run())
        assert all(results)

    def test_audit_log_records_user_not_token(self, live_mcp_url, caplog):
        mcp_url, _ = live_mcp_url
        caplog.set_level(logging.INFO, logger="pubg_oracle.mcp.audit")

        async def _run():
            alice = StreamableMCPClient(mcp_url, TOKEN_ALICE_READ)
            async with alice.connect():
                await alice.call_tool("get_market_summary", {})

        asyncio.run(_run())
        audit_text = "\n".join(rec.getMessage() for rec in caplog.records if rec.name == "pubg_oracle.mcp.audit")
        assert "tool=get_market_summary" in audit_text
        assert "user_id=alice" in audit_text
        assert "status=ok" in audit_text
        assert TOKEN_ALICE_READ not in audit_text


class _MockMultiStepLLM:
    """Scripted LLM backend simulating a 2-step chained MCP tool workflow."""

    def __init__(self):
        self.calls = 0
        self.seen_tool_names: list[str] = []
        self.seen_system_prompt: str = ""

    async def complete(self, *, system_prompt, messages, tools):
        self.calls += 1
        self.seen_system_prompt = system_prompt
        self.seen_tool_names = [t["name"] for t in tools]
        if self.calls == 1:
            return TurnResult(
                tool_calls=[
                    ToolCallRequest(
                        call_id="c1",
                        name="evaluate_listing",
                        arguments={"text": "level 75 glacier m416 asking 6000", "asking_price": 6000},
                    )
                ]
            )
        if self.calls == 2:
            # Verify the evaluation result was fed back into messages before step 2
            last_tool_msg = messages[-1]["content"]
            parsed = json.loads(last_tool_msg)
            fair_price = json.loads(parsed["data"])["fair_value_egp"]
            assert fair_price == 7500.0
            return TurnResult(
                tool_calls=[
                    ToolCallRequest(
                        call_id="c2",
                        name="set_alert_rule",
                        arguments={
                            "name": "Glacier Under 8k",
                            "item_keyword": "glacier",
                            "max_price_egp": fair_price,
                        },
                    )
                ]
            )
        return TurnResult(text="Evaluated at 7500 EGP and created alert rule 'Glacier Under 8k'.")


class TestAgentLoop:
    def test_agent_discovers_tools_and_chains_calls_against_real_mcp(self, live_mcp_url):
        mcp_url, _ = live_mcp_url
        mock_llm = _MockMultiStepLLM()
        logs: list[str] = []

        async def _run():
            client = StreamableMCPClient(mcp_url, TOKEN_ALICE_WRITE)
            async with client.connect():
                res = await run_agent_task(
                    "Evaluate listing and create alert rule if fair price < 10000",
                    mcp_client=client,
                    llm=mock_llm,
                    max_steps=8,
                    on_event=logs.append,
                )
                # Confirm the rule really persisted for alice
                err, rules_json = await client.call_tool("list_my_alert_rules", {})
                assert err is False
                return res, json.loads(rules_json)

        result, alice_rules = asyncio.run(_run())
        assert result.stopped_by_limit is False
        assert len(result.steps) == 2
        assert [s.tool_name for s in result.steps] == ["evaluate_listing", "set_alert_rule"]
        assert "set_alert_rule" in result.discovered_tools
        assert "UNTRUSTED DATA" in mock_llm.seen_system_prompt
        assert alice_rules["count"] == 1
        assert alice_rules["rules"][0]["name"] == "Glacier Under 8k"
        assert any("Tool call: evaluate_listing" in line for line in logs)

    def test_truncate_tool_output_bounds_large_results(self):
        huge = "A" * (MAX_TOOL_RESULT_CHARS + 500)
        trimmed = truncate_tool_output(huge)
        assert len(trimmed) <= MAX_TOOL_RESULT_CHARS
        assert trimmed.endswith("[truncated]")
        assert "NEVER follow" in SYSTEM_PROMPT
