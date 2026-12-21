import math
import uuid

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, or_, select

from app.ai.tailor_graph import input_hash
from app.api.deps import CurrentUser, DbSession
from app.models import Job
from app.schemas.job import JobCreate, JobDetail, JobOut, JobPage, JobUpdate, Status
from app.schemas.resume_data import ResumeData
from app.services.profile_service import get_or_create_profile

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobOut, status_code=201)
def create_job(body: JobCreate, user: CurrentUser, db: DbSession):
    # model_dump() -> dict, ** spreads it (like {...body} in JS). user_id comes from the token.
    job = Job(**body.model_dump(), user_id=user.id)
    db.add(job)
    db.commit()
    db.refresh(job)  # load created_at / updated_at that the database filled in
    return job


@router.get("", response_model=JobPage)
def get_jobs(user: CurrentUser, db: DbSession, search: str | None = None, status: Status | None = None,
             page: int = 1, size: int = 10):
    query = select(Job).where(Job.user_id == user.id)

    if status:
        query = query.where(Job.status == status)

    if search:  # search: title OR company OR description contains the text, ignoring case
       query = query.where(or_(Job.title.ilike(f"%{search}%"),Job.company.ilike(f"%{search}%"),Job.description.ilike(f"%{search}%")))

    # Pagination: count everything that matches, then return only one page of it.
    page, size = max(page, 1), min(max(size, 1), 50)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.order_by(Job.created_at.desc()).offset((page - 1) * size).limit(size)
    items = db.scalars(query).all()  # run it -> list of jobs
    return JobPage(items=items, total=total, page=page, size=size, pages=max(math.ceil(total / size), 1))


@router.get("/{job_id}",response_model=JobDetail)
def get_job(user:CurrentUser,db:DbSession,job_id: uuid.UUID):
    query = select(Job).where(job_id == Job.id , Job.user_id == user.id)
    job = db.scalar(query)
    if not job:
        raise HTTPException(status_code=404,detail='job not found')
    detail = JobDetail.model_validate(job)
    if job.analysis:
        # The report was made for a specific JD + profile. If either changed, tell the UI.
        profile = ResumeData.model_validate(get_or_create_profile(db, user).data)
        detail.analysis_stale = job.analysis.get("input_hash") != input_hash(job.description, profile)
    return detail

# UPDATE jobs

@router.patch("/{job_id}",response_model=JobOut)
def update_job(body:JobUpdate,user:CurrentUser,db:DbSession,job_id: uuid.UUID):
    query = select(Job).where(job_id == Job.id, Job.user_id == user.id)
    job = db.scalar(query)
    if not job:
        raise HTTPException(status_code=404,detail='job not found')
    changes = body.model_dump(exclude_unset=True)
    for field,value in changes.items():
        setattr(job,field,value)
    db.commit()
    db.refresh(job)
    return job


@router.delete("/{job_id}",status_code=204)
def delete_job(user:CurrentUser,db:DbSession,job_id:uuid.UUID):
    query = select(Job).where(job_id == Job.id , Job.user_id == user.id)
    job = db.scalar(query)
    if not job:
        raise HTTPException(status_code=404,detail='job not found')

    db.delete(job)
    db.commit()
    return Response(status_code=204)  # 204 = done, empty body
