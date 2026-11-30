"""
Read-only MCP tools (role: "read" or "write", readOnlyHint=True).

Every tool performs server-side validation beyond the Pydantic schema and
forwards requests to the FastAPI backend via OracleApiClient.
"""

from __future__ import annotations

import math
import re
from typing import Annotated, Any

from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_server.api_client import BackendAPIError, OracleApiClient
from mcp_server.audit import run_audited

READ_ANNOTATIONS = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    openWorldHint=False,
)

MAX_LISTING_CHARS = 5000
MAX_ASKING_PRICE = 10_000_000.0
ITEM_ID_RE = re.compile(r"^[a-zA-Z0-9_\-]{1,80}$")


def validate_listing_args(text: str, asking_price: float | None) -> tuple[str, float | None]:
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("text must not be empty")
    if len(cleaned) > MAX_LISTING_CHARS:
        raise ValueError(f"text exceeds maximum length of {MAX_LISTING_CHARS} characters")
    if asking_price is not None:
        if not isinstance(asking_price, (int, float)) or isinstance(asking_price, bool):
            raise ValueError("asking_price must be a number")
        if not math.isfinite(asking_price) or asking_price < 0 or asking_price > MAX_ASKING_PRICE:
            raise ValueError(f"asking_price must be between 0 and {int(MAX_ASKING_PRICE)}")
        asking_price = float(asking_price)
    return cleaned, asking_price


def validate_item_id(item_id: str) -> str:
    if not isinstance(item_id, str):
        raise ValueError("item_id must be a string")
    cleaned = item_id.strip()
    if not ITEM_ID_RE.match(cleaned):
        raise ValueError("item_id must be 1-80 characters of letters, digits, '_' or '-'")
    return cleaned


def validate_deals_limit(limit: int) -> int:
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("limit must be an integer")
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")
    return limit


def register_read_tools(mcp: Any, api_client: OracleApiClient) -> None:
    """Registers read-only tools on the FastMCP / MCPServer instance."""

    @mcp.tool(
        name="evaluate_listing",
        description=(
            "Evaluate a PUBG Mobile account listing text (Arabic or English) and return "
            "the estimated fair value in EGP, expected price range, deal verdict, detected items, "
            "and account security/transferability report."
        ),
        annotations=READ_ANNOTATIONS,
    )
    async def evaluate_listing(
        text: Annotated[
            str,
            Field(
                min_length=1,
                max_length=MAX_LISTING_CHARS,
                description="Raw PUBG account listing description text (1 to 5000 chars).",
            ),
        ],
        asking_price: Annotated[
            float | None,
            Field(
                default=None,
                ge=0,
                le=MAX_ASKING_PRICE,
                description="Optional seller asking price in EGP (0 to 10,000,000).",
            ),
        ] = None,
    ) -> dict[str, Any]:
        async def _run(_principal):
            cleaned_text, valid_price = validate_listing_args(text, asking_price)
            return await api_client.evaluate_listing(cleaned_text, valid_price)

        return await run_audited("evaluate_listing", "read", _run)

    @mcp.tool(
        name="get_market_summary",
        description=(
            "Get high-level PUBG account market overview: total indexed listings, average/median "
            "prices in EGP, and channel breakdown."
        ),
        annotations=READ_ANNOTATIONS,
    )
    async def get_market_summary() -> dict[str, Any]:
        async def _run(_principal):
            return await api_client.get_market_summary()

        return await run_audited("get_market_summary", "read", _run)

    @mcp.tool(
        name="get_item_price",
        description=(
            "Look up the hedonic market price index card (EGP uplift vs comparable listings) "
            "for a canonical item ID such as 'glacier_m416', 'mummy_outfit', or 'joker_fox_m416'."
        ),
        annotations=READ_ANNOTATIONS,
    )
    async def get_item_price(
        item_id: Annotated[
            str,
            Field(
                min_length=1,
                max_length=80,
                pattern=r"^[a-zA-Z0-9_\-]+$",
                description="Canonical item identifier (alphanumeric, underscores, or hyphens).",
            ),
        ],
    ) -> dict[str, Any]:
        async def _run(_principal):
            cleaned_id = validate_item_id(item_id)
            try:
                return await api_client.get_item_price(cleaned_id)
            except BackendAPIError as exc:
                if exc.status_code == 404:
                    return {"found": False, "item_id": cleaned_id, "detail": exc.detail}
                raise

        return await run_audited("get_item_price", "read", _run)

    @mcp.tool(
        name="list_recent_deals",
        description="List the most recent live deals pushed to the PUBG Oracle deals hub (1 to 50).",
        annotations=READ_ANNOTATIONS,
    )
    async def list_recent_deals(
        limit: Annotated[
            int,
            Field(default=10, ge=1, le=50, description="Maximum number of recent deals to return (1-50)."),
        ] = 10,
    ) -> dict[str, Any]:
        async def _run(_principal):
            valid_limit = validate_deals_limit(limit)
            return await api_client.get_recent_deals(valid_limit)

        return await run_audited("list_recent_deals", "read", _run)

    @mcp.tool(
        name="list_my_alert_rules",
        description=(
            "List deal alert rules owned by the authenticated caller (scoped automatically by token)."
        ),
        annotations=READ_ANNOTATIONS,
    )
    async def list_my_alert_rules() -> dict[str, Any]:
        async def _run(principal):
            return await api_client.list_user_rules(principal.user_id)

        return await run_audited("list_my_alert_rules", "read", _run)
