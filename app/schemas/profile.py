import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.resume_data import ResumeData


class ProfileUpdate(BaseModel):
    data: ResumeData


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    data: ResumeData
    updated_at: datetime


class ProfileImportOut(BaseModel):
    data: ResumeData  # parsed from the PDF, not saved yet
    warnings: list[str] = []
