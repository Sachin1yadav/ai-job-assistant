"""Job schemas."""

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
    match_score: int | None = None


class JobPage(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    size: int
    pages: int


class JobDetail(JobOut):
    analysis: dict | None = None  # MatchReport
    analysis_stale: bool = False
    cover_letter: str | None = None
