"""
HTTP client talking exclusively to the PUBG Oracle FastAPI backend (API_URL).

The MCP server never reads SQLite or local data files directly.
"""

from __future__ import annotations

import os
from typing import Any

import httpx


class BackendAPIError(RuntimeError):
    """Raised when the FastAPI backend returns an HTTP error or is unreachable."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"Backend API error ({status_code}): {detail}")


class OracleApiClient:
    """Thin async HTTP client for internal calls to http://api:8000."""

    def __init__(
        self,
        base_url: str | None = None,
        internal_token: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = 20.0,
    ):
        self.base_url = (base_url or os.getenv("API_URL", "http://api:8000")).rstrip("/")
        self._internal_token = internal_token
        self._transport = transport
        self._timeout = timeout

    def _headers(self, user_id: str | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        token = (
            self._internal_token
            if self._internal_token is not None
            else os.getenv("INTERNAL_TOKEN", "").strip()
        )
        if token:
            headers["X-Internal-Token"] = token
        if user_id:
            headers["X-User-Id"] = user_id
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        user_id: str | None = None,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=self.base_url,
            transport=self._transport,
            timeout=self._timeout,
        ) as client:
            resp = await client.request(
                method,
                path,
                headers=self._headers(user_id=user_id),
                params=params,
                json=json_body,
            )
        if resp.status_code >= 400:
            try:
                err_data = resp.json()
                detail = str(err_data.get("detail", resp.text))
            except Exception:
                detail = resp.text or f"HTTP {resp.status_code}"
            raise BackendAPIError(resp.status_code, detail)
        return resp.json()

    async def evaluate_listing(self, text: str, asking_price: float | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"text": text}
        if asking_price is not None:
            payload["asking_price"] = asking_price
        return await self._request("POST", "/evaluate", json_body=payload)

    async def get_market_summary(self) -> dict[str, Any]:
        return await self._request("GET", "/market/summary")

    async def get_item_price(self, item_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/market/item-index/{item_id}")

    async def get_recent_deals(self, limit: int) -> dict[str, Any]:
        return await self._request("GET", "/deals/recent", params={"limit": limit})

    async def list_user_rules(self, user_id: str) -> dict[str, Any]:
        return await self._request("GET", "/user/rules", user_id=user_id)

    async def upsert_user_rule(self, user_id: str, body: dict[str, Any]) -> dict[str, Any]:
        return await self._request("PUT", "/user/rules", user_id=user_id, json_body=body)

    async def delete_user_rule(self, user_id: str, rule_id: int) -> dict[str, Any]:
        return await self._request("DELETE", f"/user/rules/{rule_id}", user_id=user_id)
