"""
Write / mutating MCP tools (requires role="write", readOnlyHint=False).

All writes are scoped strictly to the authenticated token's ``user_id``;
the model cannot pass or override ``user_id``.
"""

from __future__ import annotations

import math
from typing import Annotated, Any

from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_server.api_client import OracleApiClient
from mcp_server.audit import run_audited

WRITE_ANNOTATIONS = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)

DELETE_ANNOTATIONS = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=True,
    idempotentHint=True,
    openWorldHint=False,
)

MAX_RULE_NAME = 80
MAX_KEYWORD = 120
MAX_PRICE = 10_000_000.0
MAX_PROFIT = 5_000_000.0


def validate_alert_rule_args(
    *,
    name: str,
    max_price_egp: float,
    item_keyword: str,
    min_profit_egp: float,
    enabled: bool,
    rule_id: int | None,
) -> dict[str, Any]:
    if not isinstance(name, str):
        raise ValueError("name must be a string")
    clean_name = name.strip()
    if not clean_name or len(clean_name) > MAX_RULE_NAME:
        raise ValueError(f"name must be 1-{MAX_RULE_NAME} characters")
    if any(ord(ch) < 32 for ch in clean_name):
        raise ValueError("name must not contain control characters")

    if not isinstance(item_keyword, str):
        raise ValueError("item_keyword must be a string")
    clean_kw = item_keyword.strip()
    if len(clean_kw) > MAX_KEYWORD:
        raise ValueError(f"item_keyword must be <= {MAX_KEYWORD} characters")

    if not isinstance(max_price_egp, (int, float)) or isinstance(max_price_egp, bool):
        raise ValueError("max_price_egp must be a number")
    if not math.isfinite(max_price_egp) or max_price_egp <= 0 or max_price_egp > MAX_PRICE:
        raise ValueError(f"max_price_egp must be > 0 and <= {int(MAX_PRICE)}")

    if not isinstance(min_profit_egp, (int, float)) or isinstance(min_profit_egp, bool):
        raise ValueError("min_profit_egp must be a number")
    if not math.isfinite(min_profit_egp) or min_profit_egp < 0 or min_profit_egp > MAX_PROFIT:
        raise ValueError(f"min_profit_egp must be between 0 and {int(MAX_PROFIT)}")

    if not isinstance(enabled, bool):
        raise ValueError("enabled must be a boolean")

    if rule_id is not None:
        if not isinstance(rule_id, int) or isinstance(rule_id, bool) or rule_id < 1:
            raise ValueError("rule_id must be a positive integer")

    payload: dict[str, Any] = {
        "name": clean_name,
        "item_keyword": clean_kw,
        "max_price_egp": float(max_price_egp),
        "min_profit_egp": float(min_profit_egp),
        "enabled": enabled,
    }
    if rule_id is not None:
        payload["rule_id"] = rule_id
    return payload


def register_write_tools(mcp: Any, api_client: OracleApiClient) -> None:
    """Registers write tools on the FastMCP / MCPServer instance."""

    @mcp.tool(
        name="set_alert_rule",
        description=(
            "Create or update a personal PUBG deal alert rule (requires write token). "
            "Scoped automatically to the authenticated user. Use to alert on similar items "
            "below max_price_egp or above min_profit_egp."
        ),
        annotations=WRITE_ANNOTATIONS,
    )
    async def set_alert_rule(
        name: Annotated[
            str,
            Field(min_length=1, max_length=MAX_RULE_NAME, description="Short rule name (1-80 chars)."),
        ],
        max_price_egp: Annotated[
            float,
            Field(gt=0, le=MAX_PRICE, description="Maximum asking/fair price in EGP to alert on."),
        ],
        item_keyword: Annotated[
            str,
            Field(
                default="",
                max_length=MAX_KEYWORD,
                description="Optional skin/item keyword filter (e.g. 'glacier', 'mummy', 'mclaren').",
            ),
        ] = "",
        min_profit_egp: Annotated[
            float,
            Field(default=0.0, ge=0, le=MAX_PROFIT, description="Minimum expected flip profit in EGP."),
        ] = 0.0,
        enabled: Annotated[
            bool,
            Field(default=True, description="Whether the alert rule is active."),
        ] = True,
        rule_id: Annotated[
            int | None,
            Field(default=None, ge=1, description="Optional existing rule ID owned by you to update."),
        ] = None,
    ) -> dict[str, Any]:
        async def _run(principal):
            body = validate_alert_rule_args(
                name=name,
                max_price_egp=max_price_egp,
                item_keyword=item_keyword,
                min_profit_egp=min_profit_egp,
                enabled=enabled,
                rule_id=rule_id,
            )
            return await api_client.upsert_user_rule(principal.user_id, body)

        return await run_audited("set_alert_rule", "write", _run)

    @mcp.tool(
        name="delete_alert_rule",
        description="Delete one of your own personal deal alert rules by rule_id (requires write token).",
        annotations=DELETE_ANNOTATIONS,
    )
    async def delete_alert_rule(
        rule_id: Annotated[
            int,
            Field(ge=1, description="ID of the alert rule owned by the authenticated user."),
        ],
    ) -> dict[str, Any]:
        async def _run(principal):
            if not isinstance(rule_id, int) or isinstance(rule_id, bool) or rule_id < 1:
                raise ValueError("rule_id must be a positive integer")
            return await api_client.delete_user_rule(principal.user_id, rule_id)

        return await run_audited("delete_alert_rule", "write", _run)
