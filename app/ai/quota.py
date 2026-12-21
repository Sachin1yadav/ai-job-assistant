"""Per-user daily AI quota, incremented with an atomic upsert (race-free)."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import AiUsage


def _today():
    return datetime.now(UTC).date()


def use_ai_quota(db: Session, user_id: uuid.UUID, cost: int = 1) -> None:
    """Count one action; 429 when the daily limit is reached."""
    stmt = (
        insert(AiUsage)
        .values(user_id=user_id, day=_today(), count=cost)
        .on_conflict_do_update(index_elements=["user_id", "day"], set_={"count": AiUsage.count + cost})
        .returning(AiUsage.count)
    )
    count = db.scalar(stmt)
    if count > settings.AI_DAILY_LIMIT:
        db.rollback()
        raise HTTPException(status_code=429, detail=f"You've used all {settings.AI_DAILY_LIMIT} AI actions for today. The limit keeps this free demo available for everyone. It resets tomorrow.")
    db.commit()


def refund_ai_quota(db: Session, user_id: uuid.UUID, cost: int = 1) -> None:
    """Undo one action after a provider failure."""
    row = db.get(AiUsage, (user_id, _today()))
    if row and row.count > 0:
        row.count = max(row.count - cost, 0)
        db.commit()


def usage_today(db: Session, user_id: uuid.UUID) -> dict:
    used = db.scalar(select(AiUsage.count).where(AiUsage.user_id == user_id, AiUsage.day == _today())) or 0
    return {"used": used, "limit": settings.AI_DAILY_LIMIT, "remaining": max(settings.AI_DAILY_LIMIT - used, 0)}
