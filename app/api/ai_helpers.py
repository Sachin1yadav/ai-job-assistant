# Shared helper for every AI endpoint: count it in the daily limit, refund if the AI call fails.
from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.ai.llm import AIError
from app.ai.quota import refund_ai_quota, use_ai_quota
from app.models import User


@contextmanager
def ai_action(db: Session, user: User):
    """Usage:
        with ai_action(db, user):
            result = run_some_ai(...)
    """
    use_ai_quota(db, user.id)  # 429 if the daily limit is reached
    try:
        yield
    except AIError:
        db.rollback()
        refund_ai_quota(db, user.id)  # not the user's fault: give the credit back
        raise  # main.py turns AIError into a clean JSON error
