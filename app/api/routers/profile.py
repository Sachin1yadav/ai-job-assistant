"""Master profile endpoints."""
import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, UploadFile

from app.ai.rag import sync_profile_items
from app.ai.resume_parser import parse_resume_pdf
from app.api.ai_helpers import ai_action
from app.api.deps import CurrentUser, DbSession
from app.core.db import SessionLocal
from app.schemas.profile import ProfileImportOut, ProfileOut, ProfileUpdate
from app.schemas.resume_data import ResumeData
from app.services.profile_service import get_or_create_profile

log = logging.getLogger(__name__)
router = APIRouter(prefix="/profile", tags=["profile"])


def reindex_profile(user_id: uuid.UUID, data: dict) -> None:
    """Background task; opens its own session since the request's is closed."""
    with SessionLocal() as db:
        try:
            sync_profile_items(db, user_id, ResumeData.model_validate(data))
        except Exception:
            log.exception("Profile re-index failed")


@router.get("", response_model=ProfileOut)
def get_profile(user: CurrentUser, db: DbSession):
    return get_or_create_profile(db, user)


@router.put("", response_model=ProfileOut)
def update_profile(body: ProfileUpdate, user: CurrentUser, db: DbSession, background: BackgroundTasks):
    profile = get_or_create_profile(db, user)
    profile.data = body.data.model_dump(mode="json")
    db.commit()
    db.refresh(profile)
    background.add_task(reindex_profile, user.id, profile.data)
    return profile


@router.post("/import", response_model=ProfileImportOut)
def import_resume(file: UploadFile, user: CurrentUser, db: DbSession):
    data = file.file.read()  # in memory only
    with ai_action(db, user):
        parsed, warnings = parse_resume_pdf(data)
    return ProfileImportOut(data=parsed, warnings=warnings)
