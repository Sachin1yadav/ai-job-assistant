# Resume endpoints: /api/v1/resumes. Every route needs login and only touches YOUR resumes.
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


# POST /api/v1/resumes  body: { title, job_id }  ->  new resume, a COPY of my profile
@router.post("", response_model=ResumeOut, status_code=201)
def create_resume(body: ResumeCreate, user: CurrentUser, db: DbSession):
    # 1. If a job was picked, it must be MY job (else 404). Stops linking someone else's job.
    if body.job_id:
        get_owned_or_404(db, Job, body.job_id, user)

    # 2. Read my profile: the resume starts as a copy of it.
    #    (get_or_create_profile also covers old users who have no profile yet.)
    profile = get_or_create_profile(db, user)

    # 3. Create the resume (current_version is 1 by default).
    resume = Resume(user_id=user.id, job_id=body.job_id, title=body.title, data=profile.data)
    db.add(resume)
    db.flush()  # sends the INSERT so resume.id exists, but doesn't commit yet (same trick as register)

    # 4. Save version 1 in the history.
    db.add(ResumeVersion(resume_id=resume.id, version_no=1, data=profile.data))

    db.commit()  # resume + version 1 saved together (both or neither)
    db.refresh(resume)
    return resume


# GET /api/v1/resumes?page=1&size=10  ->  my resumes, newest first, one page at a time
@router.get("", response_model=ResumePage)
def list_resumes(user: CurrentUser, db: DbSession, page: int = 1, size: int = 10):
    page, size = max(page, 1), min(max(size, 1), 50)
    total = db.scalar(select(func.count()).select_from(Resume).where(Resume.user_id == user.id))
    items = db.scalars(
        select(Resume)
        .where(Resume.user_id == user.id)
        .order_by(Resume.updated_at.desc())
        .offset((page - 1) * size)  # skip the earlier pages
        .limit(size)
    ).all()
    return ResumePage(items=items, total=total, page=page, size=size, pages=max(math.ceil(total / size), 1))


# GET /api/v1/resumes/{resume_id}  ->  one resume (the editor page loads this)
@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    # Not found, OR it's someone else's resume -> 404
    return get_owned_or_404(db, Resume, resume_id, user)


# PUT /api/v1/resumes/{resume_id}  body: { title, data }  ->  saves a NEW version (old ones are kept)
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
    db.delete(get_owned_or_404(db, Resume, resume_id, user))  # versions are deleted by CASCADE
    db.commit()
    return Response(status_code=204)


# GET /api/v1/resumes/{resume_id}/versions  ->  [{ version_no, created_at }], newest first
@router.get("/{resume_id}/versions", response_model=list[VersionOut])
def list_versions(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    get_owned_or_404(db, Resume, resume_id, user)  # ownership check first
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
