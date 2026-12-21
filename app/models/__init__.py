# Import every model here so Alembic autogenerate sees all tables.
from app.models.ai import AiUsage, ChatMessage, ProfileItem
from app.models.job import Job
from app.models.profile import Profile
from app.models.resume import Resume, ResumeVersion
from app.models.user import User

__all__ = ["AiUsage", "ChatMessage", "Job", "Profile", "ProfileItem", "Resume", "ResumeVersion", "User"]
