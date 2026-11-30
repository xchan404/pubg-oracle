"""
PUBG Oracle MCP Server (Streamable HTTP at /mcp).

Wraps the official MCP SDK FastMCP/MCPServer Streamable HTTP app with
per-request Bearer token authentication and audit logging.
"""

from __future__ import annotations

import logging
import os

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # mcp >= 2.0 renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP

from mcp.server.transport_security import TransportSecuritySettings
from starlette.types import ASGIApp

from mcp_server.api_client import OracleApiClient
from mcp_server.auth import BearerAuthMiddleware
from mcp_server.tools_read import register_read_tools
from mcp_server.tools_write import register_write_tools

logging.basicConfig(
    level=os.getenv("MCP_LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


def create_mcp_server(api_client: OracleApiClient | None = None) -> FastMCP:
    """Builds and configures the FastMCP server with read + write tools."""
    client = api_client or OracleApiClient()
    mcp = FastMCP(
        name="pubg-oracle",
        instructions=(
            "PUBG Oracle MCP server for evaluating PUBG Mobile account listings, "
            "querying market prices and recent deals, and managing per-user deal alert rules."
        ),
    )
    register_read_tools(mcp, client)
    register_write_tools(mcp, client)
    return mcp


def create_app(api_client: OracleApiClient | None = None) -> ASGIApp:
    """
    Returns the ASGI Starlette app serving Streamable HTTP at /mcp
    protected by BearerAuthMiddleware (401 on missing/invalid token).
    """
    mcp = create_mcp_server(api_client=api_client)
    # Behind Caddy TLS termination, Host header matches DOMAIN or internal service name.
    starlette_app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        host="0.0.0.0",
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    return BearerAuthMiddleware(starlette_app)


app = create_app()
