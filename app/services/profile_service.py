"""Profile helpers shared by routers."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Profile, User
from app.schemas.resume_data import Basics, ResumeData


def empty_profile_data(user: User) -> dict:
    """Blank resume prefilled with the user's name and email."""
    return ResumeData(basics=Basics(name=user.name, email=user.email)).model_dump(mode="json")


def get_or_create_profile(db: Session, user: User) -> Profile:
    """Return the user's profile, creating it for legacy users."""
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        profile = Profile(user_id=user.id, data=empty_profile_data(user))
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile
