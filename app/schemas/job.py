# JSON shapes for the /jobs endpoints.
#   "| None"  -> the value may be null
#   "= None"  -> the field may be left out (no "=" means required)
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Only these 5 values are allowed; anything else gets a 422. Same list as JOB_STATUSES in the frontend.
Status = Literal["saved", "applied", "interview", "offer", "rejected"]


# IN: body of POST /jobs. No id / user_id: the server sets id, user_id comes from the token.
class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str | None = None
    url: str | None = None
    description: str = Field(min_length=1, max_length=20_000)
    status: Status = "saved"
    notes: str | None = None


# IN: body of PATCH /jobs/{id}. Every field is optional: the frontend sends only what changed,
# e.g. just {"status": "applied"} from the dropdown.
class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    company: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = None
    url: str | None = None
    description: str | None = Field(default=None, min_length=1, max_length=20_000)
    status: Status | None = None
    notes: str | None = None


# OUT: one job, as the frontend receives it.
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


# OUT: GET /jobs (a list with page info). JobsPage.jsx reads items, page, pages.
class JobPage(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    size: int
    pages: int
