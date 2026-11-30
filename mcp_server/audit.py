"""
Audit logging and role enforcement helpers for MCP tools.

Every tool invocation logs: timestamp (UTC), tool name, user_id, status, duration_ms.
Tokens and full secrets are never logged.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import TypeVar

from mcp_server.api_client import BackendAPIError
from mcp_server.auth import TokenPrincipal, current_principal

try:
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # pragma: no cover - fallback for mcp 1.x
    try:
        from mcp.server.fastmcp.exceptions import ToolError
    except ImportError:
        ToolError = RuntimeError  # type: ignore[assignment,misc]

logger = logging.getLogger("pubg_oracle.mcp.audit")

T = TypeVar("T")


def require_principal(required_role: str = "read") -> TokenPrincipal:
    """Returns the authenticated TokenPrincipal or raises PermissionError."""
    principal = current_principal.get()
    if principal is None:
        raise PermissionError("Unauthorized: missing authenticated principal")
    if required_role == "write" and principal.role != "write":
        raise PermissionError(
            f"Forbidden: user '{principal.user_id}' has role '{principal.role}'; 'write' role required"
        )
    return principal


def log_tool_call(
    *,
    tool_name: str,
    user_id: str,
    status: str,
    duration_ms: float,
    detail: str = "",
) -> None:
    """Emits a structured audit log entry without any sensitive credentials."""
    ts = datetime.now(UTC).isoformat()
    safe_detail = detail.replace("\n", " ")[:160]
    logger.info(
        "ts=%s tool=%s user_id=%s status=%s duration_ms=%.2f detail=%s",
        ts,
        tool_name,
        user_id,
        status,
        duration_ms,
        safe_detail,
    )


async def run_audited(
    tool_name: str,
    required_role: str,
    fn: Callable[[TokenPrincipal], Awaitable[T]],
) -> T:
    """Enforces auth/role, runs the tool coroutine, and records audit telemetry."""
    start = time.perf_counter()
    principal = current_principal.get()
    uid = principal.user_id if principal is not None else "anonymous"
    try:
        verified = require_principal(required_role)
        result = await fn(verified)
        duration_ms = (time.perf_counter() - start) * 1000.0
        log_tool_call(
            tool_name=tool_name,
            user_id=verified.user_id,
            status="ok",
            duration_ms=duration_ms,
        )
        return result
    except PermissionError as exc:
        duration_ms = (time.perf_counter() - start) * 1000.0
        log_tool_call(
            tool_name=tool_name,
            user_id=uid,
            status="forbidden",
            duration_ms=duration_ms,
            detail=str(exc),
        )
        raise ToolError(str(exc)) from exc
    except (ValueError, BackendAPIError) as exc:
        duration_ms = (time.perf_counter() - start) * 1000.0
        log_tool_call(
            tool_name=tool_name,
            user_id=uid,
            status="validation_error" if isinstance(exc, ValueError) else "backend_error",
            duration_ms=duration_ms,
            detail=str(exc),
        )
        raise ToolError(str(exc)) from exc
    except Exception as exc:
        duration_ms = (time.perf_counter() - start) * 1000.0
        log_tool_call(
            tool_name=tool_name,
            user_id=uid,
            status="error",
            duration_ms=duration_ms,
            detail=type(exc).__name__,
        )
        raise
