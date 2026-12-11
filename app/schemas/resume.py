# JSON shapes for the /resumes endpoints.
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.resume_data import ResumeData


# IN: POST /resumes. React sends { title, job_id }. job_id is null when "No job" is picked.
class ResumeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    job_id: uuid.UUID | None = None


# IN: PUT /resumes/{id} (the Save button). React sends { title, data }.
class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    data: ResumeData


# OUT: one resume.
class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # build from a database object

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID | None
    job_title: str | None  # title of the linked job, shown in the Resumes list
    title: str
    data: ResumeData
    current_version: int
    match_report: dict | None  # filled by AI in Phase 2
    created_at: datetime
    updated_at: datetime


# OUT: GET /resumes (list with page info).
class ResumePage(BaseModel):
    items: list[ResumeOut]
    total: int
    page: int
    size: int
    pages: int


# OUT: one entry in the version dropdown.
class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_no: int
    created_at: datetime


# OUT: one old version WITH its content. Extends VersionOut -> already has version_no + created_at.
class VersionDetail(VersionOut):
    data: ResumeData
