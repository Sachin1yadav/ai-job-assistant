from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.ai.llm import AIError
from app.ai.quota import refund_ai_quota, use_ai_quota
from app.models import User


@contextmanager
def ai_action(db: Session, user: User):
    """Charge one AI action; refund it if the provider call fails."""
    use_ai_quota(db, user.id)
    try:
        yield
    except AIError:
        db.rollback()
        refund_ai_quota(db, user.id)
        raise
