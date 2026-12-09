import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # The link to the user:
    #   ForeignKey("users.id") -> must be a real user's id
    #   unique=True            -> one profile per user
    #   index=True             -> fast lookup by user_id
    #   ondelete="CASCADE"     -> delete the user = delete their profile too
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )

    # The whole resume as one JSON object. Its shape is checked by ResumeData (schemas/resume_data.py).
    data: Mapped[dict] = mapped_column(JSONB)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
