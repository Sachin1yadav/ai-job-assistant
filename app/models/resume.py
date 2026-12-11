import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.job import Job


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # CASCADE: delete the user -> their resumes are deleted too
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # SET NULL: delete the job -> the resume STAYS, job_id just becomes empty
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200))
    data: Mapped[dict] = mapped_column(JSONB)
    current_version: Mapped[int] = mapped_column(default=1)
    match_report: Mapped[dict | None] = mapped_column(JSONB)  # filled by AI in Phase 2
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Not a column. Lets you write resume.job to get the linked Job (found through job_id).
    job: Mapped[Job | None] = relationship()

    # Not a column either. Read like a field: resume.job_title. ResumeOut uses it.
    @property
    def job_title(self) -> str | None:
        return self.job.title if self.job else None


class ResumeVersion(Base):
    __tablename__ = "resume_versions"
    __table_args__ = (UniqueConstraint("resume_id", "version_no"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    version_no: Mapped[int]
    data: Mapped[dict] = mapped_column(JSONB)  # snapshot of the content at that Save
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
