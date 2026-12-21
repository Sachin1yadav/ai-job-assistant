"""Request/response schemas for /resumes."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.resume_data import ResumeData


class ResumeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    job_id: uuid.UUID | None = None


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    data: ResumeData


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID | None
    job_title: str | None
    title: str
    data: ResumeData
    current_version: int
    match_report: dict | None
    created_at: datetime
    updated_at: datetime


class ResumePage(BaseModel):
    items: list[ResumeOut]
    total: int
    page: int
    size: int
    pages: int


class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_no: int
    created_at: datetime


class VersionDetail(VersionOut):
    data: ResumeData
