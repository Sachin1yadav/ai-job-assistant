# JSON shapes for the /profile endpoints.
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.resume_data import ResumeData


# IN: body of PUT /profile  ->  { "data": { "basics": {...}, "skills": [...], ... } }
class ProfileUpdate(BaseModel):
    data: ResumeData


# OUT: what GET /profile and PUT /profile return
class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    data: ResumeData
    updated_at: datetime
