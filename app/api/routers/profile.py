# Profile endpoints: /api/v1/profile. Both need login, and only touch YOUR profile.
from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.profile import ProfileOut, ProfileUpdate
from app.services.profile_service import get_or_create_profile

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
def get_profile(user: CurrentUser, db: DbSession):
    return get_or_create_profile(db, user)


@router.put("", response_model=ProfileOut)
def update_profile(body: ProfileUpdate, user: CurrentUser, db: DbSession):
    profile = get_or_create_profile(db, user)
    profile.data = body.data.model_dump(mode="json")
    db.commit()
    db.refresh(profile)  # reload updated_at from the DB
    return profile
