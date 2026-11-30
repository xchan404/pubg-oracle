"""Entrypoint for `python -m mcp_server`."""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("MCP_PORT", "8001"))
    uvicorn.run("mcp_server.server:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
