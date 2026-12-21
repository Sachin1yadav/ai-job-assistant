"""Daily AI limit per user, so one user (or a bot) can't use up the whole free API quota.

One row per (user, day). "INSERT ... ON CONFLICT DO UPDATE" (an "upsert") creates the row or
adds 1 to it in a single, safe SQL statement: two requests at the same time can't both read
the old count and skip the limit.
"""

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
    """Call at the start of every AI endpoint. Raises 429 when the limit is reached."""
    stmt = (
        insert(AiUsage)
        .values(user_id=user_id, day=_today(), count=cost)
        .on_conflict_do_update(index_elements=["user_id", "day"], set_={"count": AiUsage.count + cost})
        .returning(AiUsage.count)
    )
    count = db.scalar(stmt)
    if count > settings.AI_DAILY_LIMIT:
        db.rollback()  # don't count a request we refuse
        raise HTTPException(status_code=429, detail=f"Daily AI limit reached ({settings.AI_DAILY_LIMIT}). Try again tomorrow.")
    db.commit()


def refund_ai_quota(db: Session, user_id: uuid.UUID, cost: int = 1) -> None:
    """The AI call failed (provider down, rate limit): give the credit back."""
    row = db.get(AiUsage, (user_id, _today()))
    if row and row.count > 0:
        row.count = max(row.count - cost, 0)
        db.commit()


def usage_today(db: Session, user_id: uuid.UUID) -> dict:
    used = db.scalar(select(AiUsage.count).where(AiUsage.user_id == user_id, AiUsage.day == _today())) or 0
    return {"used": used, "limit": settings.AI_DAILY_LIMIT, "remaining": max(settings.AI_DAILY_LIMIT - used, 0)}
