#   "| None"  -> the value may be null
#   "= None"  -> the field may be left out (no "=" means required)
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["saved", "applied", "interview", "offer", "rejected"]


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str | None = None
    url: str | None = None
    description: str = Field(min_length=1, max_length=20_000)
    status: Status = "saved"
    notes: str | None = None



class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    company: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = None
    url: str | None = None
    description: str | None = Field(default=None, min_length=1, max_length=20_000)
    status: Status | None = None
    notes: str | None = None


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    company: str
    location: str | None
    url: str | None
    description: str
    status: Status
    notes: str | None
    created_at: datetime
    updated_at: datetime
    match_score: int | None = None  # from the AI report, None if not analyzed yet


class JobPage(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    size: int
    pages: int


# OUT: GET /jobs/{id}. The list stays light; the detail page also gets the AI results.
class JobDetail(JobOut):
    analysis: dict | None = None  # the AI match report (see app/ai/schemas.py MatchReport)
    analysis_stale: bool = False  # True = the JD or the profile changed since the report was made
    cover_letter: str | None = None
