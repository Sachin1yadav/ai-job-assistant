# Tables used only by the AI features (Phase 2).
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import settings
from app.core.db import Base


class ProfileItem(Base):
    """One small piece of the profile (a bullet, a project, a skill group) + its embedding.

    Embedding = a list of 384 numbers that captures the MEANING of the text.
    Texts with similar meaning get similar numbers, so we can search by meaning
    ("built APIs" finds "created REST endpoints with FastAPI"). This is the "R" in RAG.
    """

    __tablename__ = "profile_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[str] = mapped_column(String(64))  # id inside ResumeData, e.g. "b_1a2b3c4d"
    kind: Mapped[str] = mapped_column(String(20))  # "experience" | "project" | "skills" | "summary" | "education"
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.EMBEDDING_DIMENSIONS))


class AiUsage(Base):
    """How many AI actions a user did on a given day. Primary key = (user_id, day)."""

    __tablename__ = "ai_usage"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    count: Mapped[int] = mapped_column(default=0)


class ChatMessage(Base):
    """Resume Coach chat history. The LLM has no memory, so we store messages and resend recent ones."""

    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Optional: a chat can be about one job. Deleting the job deletes that chat.
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
