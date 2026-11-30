"""
Runtime MCP Streamable HTTP client wrapper used by the in-app AI agent.

Discovers tools via `list_tools()` at runtime and invokes them with the
agent's own per-user Bearer token (MCP_AGENT_TOKEN).
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client


def _extract_tool_output(result: Any) -> str:
    """Extracts text/JSON payload from an MCP CallToolResult."""
    structured = getattr(result, "structured_content", None)
    if structured is None:
        structured = getattr(result, "structuredContent", None)
    if structured is not None:
        return json.dumps(structured, ensure_ascii=False)
    parts: list[str] = []
    for item in getattr(result, "content", None) or []:
        text = getattr(item, "text", None)
        if text is not None:
            parts.append(text)
        else:
            parts.append(str(item))
    return "\n".join(parts)


class StreamableMCPClient:
    """Stateful helper managing a Streamable HTTP ClientSession to /mcp."""

    def __init__(self, mcp_url: str, token: str):
        self.mcp_url = mcp_url
        self.token = token
        self._session: ClientSession | None = None

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[StreamableMCPClient]:
        if not self.token:
            raise RuntimeError("MCP_AGENT_TOKEN is required to authenticate with the MCP server")
        http_client = httpx2.AsyncClient(
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=30.0,
        )
        async with http_client:
            async with streamable_http_client(self.mcp_url, http_client=http_client) as streams:
                read_stream, write_stream = streams[0], streams[1]
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    self._session = session
                    try:
                        yield self
                    finally:
                        self._session = None

    async def list_tools(self) -> list[Any]:
        if self._session is None:
            raise RuntimeError("MCP client is not connected")
        result = await self._session.list_tools()
        return list(result.tools)

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        if self._session is None:
            raise RuntimeError("MCP client is not connected")
        result = await self._session.call_tool(name, arguments=arguments)
        is_error = bool(
            getattr(result, "is_error", False) or getattr(result, "isError", False)
        )
        return is_error, _extract_tool_output(result)


def build_mcp_client_from_env() -> StreamableMCPClient:
    url = os.getenv("MCP_URL", "http://mcp:8001/mcp").strip()
    token = os.getenv("MCP_AGENT_TOKEN", "").strip()
    return StreamableMCPClient(mcp_url=url, token=token)
