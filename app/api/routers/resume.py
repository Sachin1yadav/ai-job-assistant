# Resume endpoints: /api/v1/resumes. Every route needs login and only touches YOUR resumes.
import uuid

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession, get_owned_or_404
from app.models import Job, Resume, ResumeVersion
from app.schemas.resume import ResumeCreate, ResumeOut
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


# GET /api/v1/resumes/{resume_id}  ->  one resume (the editor page loads this)
@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    # Not found, OR it's someone else's resume -> 404
    return get_owned_or_404(db, Resume, resume_id, user)
