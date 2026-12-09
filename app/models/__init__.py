# All tables in one place, so other files can do:  from app.models import User, Profile
# Alembic also imports this to find every table. New model? Add it here.
from app.models.profile import Profile
from app.models.user import User
from app.models.job import Job

__all__ = ["Profile", "User", "Job"]
