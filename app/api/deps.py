# DEPENDENCIES = small functions FastAPI runs BEFORE your endpoint, and passes the result in.
# In routers you just write  user: CurrentUser, db: DbSession  and FastAPI fills them.
import uuid
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.core.security import decode_access_token
from app.models import User


def get_db():
    """One DB session per request, always closed at the end."""
    db = SessionLocal()
    try:
        yield db  # the endpoint runs here
    finally:
        db.close()


bearer = HTTPBearer()  # reads the "Authorization: Bearer <token>" header (401 if missing)


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Token -> user id -> User row. Any problem = 401."""
    try:
        user_id = uuid.UUID(decode_access_token(creds.credentials))
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# Short names to use in routers
DbSession = Annotated[Session, Depends(get_db)]  # "give me a database session"
CurrentUser = Annotated[User, Depends(get_current_user)]  # "this endpoint needs login"


# For Step 11 (jobs/resumes): load a row only if it belongs to this user.
# Someone else's row -> 404, so users can never see each other's data.
def get_owned_or_404(db: Session, model, obj_id: uuid.UUID, user: User):
    obj = db.scalar(select(model).where(model.id == obj_id, model.user_id == user.id))
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    return obj
