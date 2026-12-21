"""FastAPI dependencies: DB session, current user, ownership checks."""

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
        yield db
    finally:
        db.close()


bearer = HTTPBearer()


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Resolve the bearer token to a User, or 401."""
    try:
        user_id = uuid.UUID(decode_access_token(creds.credentials))
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def get_owned_or_404(db: Session, model, obj_id: uuid.UUID, user: User):
    """Load a row owned by `user`; 404 (not 403) so other users' ids aren't revealed."""
    obj = db.scalar(select(model).where(model.id == obj_id, model.user_id == user.id))
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    return obj
