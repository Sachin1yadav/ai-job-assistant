from app.core.db import Base
import uuid
from sqlalchemy.orm import mapped_column , Mapped
from sqlalchemy import String,Text , func , DateTime, ForeignKey
from datetime import datetime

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
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at : Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())

