import uuid
from fastapi import APIRouter,HTTPException,Response
from sqlalchemy import or_, select

from app.api.deps import CurrentUser, DbSession
from app.models import Job
from app.schemas.job import JobCreate, JobOut, JobPage, JobUpdate, Status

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
def get_jobs(user: CurrentUser, db: DbSession, search: str | None = None, status: Status | None = None):
    query = select(Job).where(Job.user_id == user.id)

    if status:
        query = query.where(Job.status == status)

    if search:  # search: title OR company contains the text, ignoring case
       query = query.where(or_(Job.title.ilike(f"%{search}%"),Job.company.ilike(f"%{search}%"),Job.description.ilike(f"%{search}%")))
    query = query.order_by(Job.created_at.desc())
    items = db.scalars(query).all()  # run it -> list of jobs
    return JobPage(items=items, total=len(items), page=1, size=len(items), pages=1)


@router.get("/{job_id}",response_model=JobOut)
def get_job(user:CurrentUser,db:DbSession,job_id: uuid.UUID):
    query = select(Job).where(job_id == Job.id , Job.user_id == user.id)
    job = db.scalar(query)
    if not job:
        raise HTTPException(status_code=404,detail='job not found')
    return job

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
