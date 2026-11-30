"""
Per-user Deal Alert Rules API
============================

Provides CRUD endpoints for per-user alert rules stored in SQLite via SQLAlchemy.
Access is strictly scoped by the ``X-User-Id`` header (supplied by the trusted
MCP server after Bearer token verification). When ``INTERNAL_TOKEN`` is set,
requests must also carry a matching ``X-Internal-Token`` header.
"""

from __future__ import annotations

import hmac
import math
import os
import re
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.db import get_db, init_db
from database.models import UserAlertRule

try:
    init_db()
except Exception:  # pragma: no cover - defensive during import-only checks
    pass

router = APIRouter(prefix="/user", tags=["user-rules"])

USER_ID_RE = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")
MAX_RULES_PER_USER = 50


def _require_internal_caller(
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> str:
    """Validates internal service token (if configured) and returns the scoped user_id."""
    expected = os.getenv("INTERNAL_TOKEN", "").strip()
    if expected:
        if not x_internal_token or not hmac.compare_digest(x_internal_token, expected):
            raise HTTPException(status_code=401, detail="Invalid internal token")

    uid = (x_user_id or "").strip()
    if not uid or not USER_ID_RE.match(uid):
        raise HTTPException(status_code=400, detail="Valid X-User-Id header is required")
    return uid


def _serialize_rule(rule: UserAlertRule) -> dict:
    return {
        "id": rule.id,
        "user_id": rule.user_id,
        "name": rule.name,
        "item_keyword": rule.item_keyword,
        "max_price_egp": rule.max_price_egp,
        "min_profit_egp": rule.min_profit_egp,
        "enabled": rule.enabled,
        "created_at": rule.created_at.isoformat() if rule.created_at else None,
        "updated_at": rule.updated_at.isoformat() if rule.updated_at else None,
    }


class UserAlertRulePayload(BaseModel):
    rule_id: int | None = Field(default=None, ge=1)
    name: str = Field(..., min_length=1, max_length=80)
    item_keyword: str = Field(default="", max_length=120)
    max_price_egp: float = Field(..., gt=0, le=10_000_000)
    min_profit_egp: float = Field(default=0.0, ge=0, le=5_000_000)
    enabled: bool = True


@router.get("/rules")
def list_user_rules(
    user_id: str = Depends(_require_internal_caller),
    db: Session = Depends(get_db),
):
    """Returns alert rules belonging strictly to the authenticated user."""
    rules = list(
        db.scalars(
            select(UserAlertRule)
            .where(UserAlertRule.user_id == user_id)
            .order_by(UserAlertRule.updated_at.desc(), UserAlertRule.id.desc())
        )
    )
    return {"user_id": user_id, "count": len(rules), "rules": [_serialize_rule(r) for r in rules]}


@router.put("/rules")
def upsert_user_rule(
    payload: UserAlertRulePayload,
    user_id: str = Depends(_require_internal_caller),
    db: Session = Depends(get_db),
):
    """Creates or updates a per-user alert rule with strict ownership checks."""
    name = payload.name.strip()
    keyword = payload.item_keyword.strip()
    if not name:
        raise HTTPException(status_code=422, detail="name must not be blank")
    if not math.isfinite(payload.max_price_egp) or not math.isfinite(payload.min_profit_egp):
        raise HTTPException(status_code=422, detail="numeric fields must be finite")

    existing: UserAlertRule | None = None
    if payload.rule_id is not None:
        existing = db.scalar(
            select(UserAlertRule).where(
                UserAlertRule.id == payload.rule_id,
                UserAlertRule.user_id == user_id,
            )
        )
        if existing is None:
            raise HTTPException(status_code=404, detail="Alert rule not found for this user")
    else:
        existing = db.scalar(
            select(UserAlertRule).where(
                UserAlertRule.user_id == user_id,
                UserAlertRule.name == name,
            )
        )

    now = datetime.utcnow()
    if existing is not None:
        existing.name = name
        existing.item_keyword = keyword
        existing.max_price_egp = float(payload.max_price_egp)
        existing.min_profit_egp = float(payload.min_profit_egp)
        existing.enabled = bool(payload.enabled)
        existing.updated_at = now
        db.commit()
        db.refresh(existing)
        return {"status": "updated", "rule": _serialize_rule(existing)}

    current_count = len(
        list(db.scalars(select(UserAlertRule.id).where(UserAlertRule.user_id == user_id)))
    )
    if current_count >= MAX_RULES_PER_USER:
        raise HTTPException(status_code=400, detail=f"Rule limit ({MAX_RULES_PER_USER}) reached")

    rule = UserAlertRule(
        user_id=user_id,
        name=name,
        item_keyword=keyword,
        max_price_egp=float(payload.max_price_egp),
        min_profit_egp=float(payload.min_profit_egp),
        enabled=bool(payload.enabled),
        created_at=now,
        updated_at=now,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"status": "created", "rule": _serialize_rule(rule)}


@router.delete("/rules/{rule_id}")
def delete_user_rule(
    rule_id: int,
    user_id: str = Depends(_require_internal_caller),
    db: Session = Depends(get_db),
):
    """Deletes an alert rule only if owned by the authenticated user."""
    rule = db.scalar(
        select(UserAlertRule).where(
            UserAlertRule.id == rule_id,
            UserAlertRule.user_id == user_id,
        )
    )
    if rule is None:
        raise HTTPException(status_code=404, detail="Alert rule not found for this user")
    db.delete(rule)
    db.commit()
    return {"status": "deleted", "rule_id": rule_id}
