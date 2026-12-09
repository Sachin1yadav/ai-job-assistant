# Database connection. Everything that talks to Postgres starts here.
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# engine = the connection to the database.
# pool_pre_ping: Neon closes idle connections, this reconnects automatically.
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# SessionLocal() gives a "session": your handle to read/write rows during one request.
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# Every table class (User, Profile, ...) extends Base. Alembic reads Base to know all tables.
class Base(DeclarativeBase):
    pass
