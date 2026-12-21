import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Job(Base):
    __tablename__ ="jobs"

    id: Mapped[uuid.UUID]=mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'),index=True)
    title: Mapped[str] = mapped_column(String(200))
    company: Mapped[str] = mapped_column(String(200))
    location: Mapped[str | None] = mapped_column(String(200))
    url: Mapped[str | None] = mapped_column(String(500))
    description:Mapped[str] = mapped_column(Text)
    status:Mapped[str] = mapped_column(String(20),default='saved')
    notes : Mapped[str | None] = mapped_column(Text)
    # Phase 2 (AI): saved results, so we don't pay for the same AI call twice.
    analysis: Mapped[dict | None] = mapped_column(JSONB)  # match report: score, strengths, gaps...
    cover_letter: Mapped[str | None] = mapped_column(Text)
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())

    # Not a column: read like a field (job.match_score). JobOut uses it for the jobs list.
    @property
    def match_score(self) -> int | None:
        return self.analysis.get("score") if self.analysis else None
