# All tables in one place, so other files can do:  from app.models import User, Profile
# Alembic also imports this to find every table. New model? Add it here.
from app.models.job import Job
from app.models.profile import Profile
from app.models.resume import Resume, ResumeVersion
from app.models.user import User

__all__ = ["Job", "Profile", "Resume", "ResumeVersion", "User"]
