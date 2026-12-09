# SERVICE = shared logic used by more than one router (here: auth.py and profile.py).
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Profile, User
from app.schemas.resume_data import Basics, ResumeData


def empty_profile_data(user: User) -> dict:
    """A blank resume with the user's name and email filled in."""
    return ResumeData(basics=Basics(name=user.name, email=user.email)).model_dump(mode="json")


def get_or_create_profile(db: Session, user: User) -> Profile:
    """Find the user's profile. Users made before profiles existed have none, so create it."""
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        profile = Profile(user_id=user.id, data=empty_profile_data(user))
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile
