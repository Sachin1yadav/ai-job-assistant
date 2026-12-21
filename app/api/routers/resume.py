"""Resume CRUD with version history. All routes are scoped to the current user."""
import math
import uuid

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, get_owned_or_404
from app.models import Job, Resume, ResumeVersion
from app.schemas.resume import (
    ResumeCreate,
    ResumeOut,
    ResumePage,
    ResumeUpdate,
    VersionDetail,
    VersionOut,
)
from app.services.profile_service import get_or_create_profile

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeOut, status_code=201)
def create_resume(body: ResumeCreate, user: CurrentUser, db: DbSession):
    if body.job_id:
        get_owned_or_404(db, Job, body.job_id, user)

    # A new resume starts as a copy of the profile.
    profile = get_or_create_profile(db, user)

    resume = Resume(user_id=user.id, job_id=body.job_id, title=body.title, data=profile.data)
    db.add(resume)
    db.flush()  # assigns resume.id

    db.add(ResumeVersion(resume_id=resume.id, version_no=1, data=profile.data))

    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=ResumePage)
def list_resumes(user: CurrentUser, db: DbSession, page: int = 1, size: int = 10):
    page, size = max(page, 1), min(max(size, 1), 50)
    total = db.scalar(select(func.count()).select_from(Resume).where(Resume.user_id == user.id))
    items = db.scalars(
        select(Resume)
        .where(Resume.user_id == user.id)
        .order_by(Resume.updated_at.desc())
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return ResumePage(items=items, total=total, page=page, size=size, pages=max(math.ceil(total / size), 1))


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return get_owned_or_404(db, Resume, resume_id, user)


@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume(resume_id: uuid.UUID, body: ResumeUpdate, user: CurrentUser, db: DbSession):
    resume = get_owned_or_404(db, Resume, resume_id, user)
    data = body.data.model_dump(mode="json")
    resume.current_version += 1
    resume.data = data
    if body.title:
        resume.title = body.title
    db.add(ResumeVersion(resume_id=resume.id, version_no=resume.current_version, data=data))
    db.commit()
    db.refresh(resume)
    return resume


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    db.delete(get_owned_or_404(db, Resume, resume_id, user))
    db.commit()
    return Response(status_code=204)


@router.get("/{resume_id}/versions", response_model=list[VersionOut])
def list_versions(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    get_owned_or_404(db, Resume, resume_id, user)
    return db.scalars(
        select(ResumeVersion).where(ResumeVersion.resume_id == resume_id).order_by(ResumeVersion.version_no.desc())
    ).all()


@router.get("/{resume_id}/versions/{version_no}", response_model=VersionDetail)
def get_version(resume_id: uuid.UUID, version_no: int, user: CurrentUser, db: DbSession):
    get_owned_or_404(db, Resume, resume_id, user)
    version = db.scalar(
        select(ResumeVersion).where(ResumeVersion.resume_id == resume_id, ResumeVersion.version_no == version_no)
    )
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    return version
