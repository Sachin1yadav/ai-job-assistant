# Phase 1 — Backend: Python + FastAPI + SQL

Build the backend step by step. Each step = **what**, **why**, **file**, **code**, **check**.
Type the code yourself (don't paste); that's how it sticks.

When a step is done, the matching page in the React app starts working.

---

## Step 0 — Setup

**What:** a virtual environment with the packages from `requirements.txt`.

**Why:** each project keeps its own package versions.

Open a terminal in `ai-job/`, then run:

```powershell
# 1. Old uv files are not needed (we use pip + requirements.txt)
Remove-Item -Recurse -Force .venv, pyproject.toml, uv.lock -ErrorAction SilentlyContinue

# 2. Create and activate the venv
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install packages
pip install -r requirements.txt
```

`(.venv)` now shows in your terminal. Activate it again in every new terminal.

**Packages** (all in `requirements.txt`):

| Package | Used for |
|---|---|
| `fastapi[standard]` | the API + `uvicorn` (server) + `pydantic-settings` + `email-validator` |
| `sqlalchemy` | database tables as Python classes |
| `psycopg[binary]` | PostgreSQL driver |
| `alembic` | create/change tables |
| `pyjwt` | login token |
| `pwdlib[argon2]` | password hashing |
| `pytest` | tests |

### Final folder structure

The folders already exist. You'll fill these files:

```
ai-job/
├── .env                    secrets (never commit)
├── requirements.txt
├── alembic/                created in Step 5
├── app/
│   ├── main.py             create app, add routers
│   ├── core/
│   │   ├── config.py       read .env
│   │   ├── db.py           database connection
│   │   └── security.py     hash password, make/read JWT
│   ├── models/             DATABASE TABLES
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── profile.py
│   │   ├── job.py
│   │   └── resume.py
│   ├── schemas/            JSON IN / OUT (Pydantic)
│   │   ├── user.py
│   │   ├── resume_data.py
│   │   ├── profile.py
│   │   ├── job.py
│   │   └── resume.py
│   └── api/
│       ├── deps.py         get_db, get_current_user, get_owned_or_404
│       └── routers/        ENDPOINTS
│           ├── auth.py     register, login, me
│           ├── users.py    update name, change password, delete account
│           ├── profile.py
│           ├── jobs.py
│           └── resumes.py
└── tests/
```

The rule: **models** = tables, **schemas** = JSON shape, **routers** = URLs.

Add an empty `__init__.py` to `app/`, `app/core/`, `app/api/`, `app/api/routers/` and `app/schemas/`. It makes `from app.core.config import settings` work.

---

## Step 1 — Database (Neon, free)

**What:** a PostgreSQL database in the cloud.

1. Sign up at **neon.tech** and create a project `ai-job`.
2. **Branches** → create `dev` and `test`.
3. Copy each connection string and change `postgresql://` to `postgresql+psycopg://`.
4. Copy `.env.example` to `.env` and fill it:

```env
DATABASE_URL=postgresql+psycopg://...dev...
TEST_DATABASE_URL=postgresql+psycopg://...test...
SECRET_KEY=<run: python -c "import secrets; print(secrets.token_urlsafe(48))">
```

---

## Step 2 — Config

**What:** one `settings` object with all values from `.env`.

**Why:** the rest of the code imports `settings` and never reads `.env` itself.

**File:** `app/core/config.py`

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    TEST_DATABASE_URL: str | None = None  # used by pytest only


settings = Settings()
```

---

## Step 3 — Database connection

**What:** `engine` = connection pool, `SessionLocal` = one session per request, `Base` = parent class of every table.

**File:** `app/core/db.py`

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# pool_pre_ping: Neon closes idle connections, this reconnects automatically
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass
```

---

## Step 4 — First run + check the DB connection

**File:** `app/main.py` (first version; it grows in Step 8)

```python
from fastapi import FastAPI
from sqlalchemy import text

from app.core.db import engine

app = FastAPI(title="AI Job Assistant")


@app.get("/health")
def health():
    # Runs "SELECT 1" on Neon. If the DATABASE_URL is wrong, this raises an error.
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
```

**Run:**

```powershell
uvicorn app.main:app --reload
```

**Check:** open http://localhost:8000/health → `{"status":"ok","database":"connected"}`.

If it fails, read the error in the terminal:

| Error | Fix |
|---|---|
| `No module named 'psycopg2'` | the URL must start with `postgresql+psycopg://` |
| `password authentication failed` | copy the connection string from Neon again |
| `No module named 'sqlalchemy'` | the venv isn't active, or Step 0 `pip install` wasn't run |

**Test page:** http://localhost:8000/docs is FastAPI's **built-in** page to try every endpoint. Nothing to install; FastAPI makes it from your code. Use it to test the API before the React app.

---

## Step 5 — `users` table + Alembic

**What:** the `User` model, then Alembic creates the table in Neon.

**Why Alembic:** it records every table change as a file, so dev, test and production databases stay the same.

**File:** `app/models/user.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- `Mapped[str]` = NOT NULL column, `Mapped[str | None]` = nullable column
- `unique=True` → two users can't have the same email
- `default=uuid.uuid4` → the id is created in Python

**File:** `app/models/__init__.py`. Import every model here, or Alembic won't see it.

```python
from app.models.user import User
```

**Set up Alembic (once):**

```powershell
alembic init alembic
```

**Edit `alembic/env.py`.** Add these lines under `from alembic import context`:

```python
from app.core.config import settings
from app.core.db import Base
import app.models  # noqa: F401  (loads all tables)
```

Under `config = context.config`, add:

```python
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%"))
```

Replace `target_metadata = None` with:

```python
target_metadata = Base.metadata
```

**Create the table:**

```powershell
alembic revision --autogenerate -m "create users"   # writes a file in alembic/versions/
alembic upgrade head                                # runs it on the database
```

**Check:** Neon → Tables → `users` exists.

**Every time you add or change a model:** run the same 2 commands with a new message.

---

## Step 6 — Password hashing + JWT

**What:**
- `hash_password` / `verify_password`: we never store the real password.
- `create_access_token`: after login, the user gets a token with their id inside.
- `decode_access_token`: reads the id back from the token on every request.

**File:** `app/core/security.py`

```python
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hash = PasswordHash.recommended()  # argon2
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(user_id) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str:
    """Returns the user id. Raises jwt.InvalidTokenError if the token is bad or expired."""
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    return payload["sub"]
```

---

## Step 7 — User schemas

**What:** the JSON that comes in (`RegisterIn`, `LoginIn`) and goes out (`UserOut`).

**Why:** FastAPI validates input automatically (bad email → error 422), and `UserOut` has no password field, so it can never leak.

**File:** `app/schemas/user.py`

```python
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    # from_attributes: build this from a SQLAlchemy object (user.name, user.email, ...)
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    created_at: datetime
    # no password here → it can never be sent to the client


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
```

---

## Step 8 — Register, login, me

**File:** `app/api/deps.py`. These shared helpers get injected into endpoints with `Depends`.

```python
import uuid
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.core.security import decode_access_token
from app.models import User


def get_db():
    """One DB session per request, always closed at the end."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


bearer = HTTPBearer()


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Reads 'Authorization: Bearer <token>' and returns the logged-in user (or 401)."""
    try:
        user_id = uuid.UUID(decode_access_token(creds.credentials))
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# Short names to use in routers
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def get_owned_or_404(db: Session, model, obj_id: uuid.UUID, user: User):
    """Load a row only if it belongs to this user. Someone else's row → 404."""
    obj = db.scalar(select(model).where(model.id == obj_id, model.user_id == user.id))
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    return obj
```

- `get_db`: opens a DB session for the request and closes it after
- `get_current_user`: reads the token → returns the `User` or error 401
- `get_owned_or_404`: used from Step 11, so user A can never read user B's data

**File:** `app/api/routers/auth.py` (first version; Step 10 adds the profile)

```python
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.user import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: DbSession):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(name=body.name, email=email, hashed_password=hash_password(body.password))
    db.add(user)
    db.commit()
    return user


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: DbSession):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenOut(access_token=create_access_token(user.id), user=user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
```

**File:** `app/main.py`. Add the router and CORS. CORS lets the React app (port 5173) call the API (port 8000).

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import auth
from app.core.config import settings

app = FastAPI(title="AI Job Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
```

**Check (React app):** `cd frontend` then `npm run dev`. Register at http://localhost:5173, then log in. The navbar shows your name. (The Jobs page shows an error until Step 11.)

**Check (/docs):** `POST /api/v1/auth/login` → copy `access_token` → click **Authorize** → paste it → `GET /api/v1/auth/me` works.

---

## Step 9 — Account settings

**What:** change name, change password, delete account. This powers the Settings page.

**File:** `app/api/routers/users.py`

```python
from fastapi import APIRouter, HTTPException, Response

from app.api.deps import CurrentUser, DbSession
from app.core.security import hash_password, verify_password
from app.schemas.user import PasswordChange, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: CurrentUser, db: DbSession):
    user.name = body.name
    db.commit()
    return user


@router.post("/me/password", status_code=204)
def change_password(body: PasswordChange, user: CurrentUser, db: DbSession):
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is wrong")
    user.hashed_password = hash_password(body.new_password)
    db.commit()
    return Response(status_code=204)


@router.delete("/me", status_code=204)
def delete_me(user: CurrentUser, db: DbSession):
    db.delete(user)  # ON DELETE CASCADE removes profile, jobs, resumes
    db.commit()
    return Response(status_code=204)
```

**Add to `main.py`:** `from app.api.routers import auth, users` and `app.include_router(users.router, prefix="/api/v1")`.

---

## Step 10 — User profile

**What:** every user has **one** profile, which holds their resume data as JSON.

**Why JSON (JSONB)?** A resume has nested lists (experience → bullets). One JSON column is simpler than 6 tables, and Pydantic checks its shape.

**File:** `app/models/profile.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # unique=True → one profile per user. CASCADE → deleting the user deletes the profile.
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    data: Mapped[dict] = mapped_column(JSONB)  # the ResumeData JSON
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

Add `from app.models.profile import Profile` to `app/models/__init__.py`.

**File:** `app/schemas/resume_data.py`. This is the shape of a resume, used by the profile **and** every resume.

```python
# The shape of a resume. Used by the profile AND every resume.
from pydantic import BaseModel, EmailStr


class Link(BaseModel):
    label: str | None = None
    url: str


class Bullet(BaseModel):
    id: str
    text: str
    source_id: str | None = None  # Phase 2: which profile item this came from


class Basics(BaseModel):
    name: str
    headline: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    location: str | None = None
    links: list[Link] = []


class SkillGroup(BaseModel):
    id: str
    group: str
    items: list[str] = []


class Experience(BaseModel):
    id: str
    company: str
    role: str
    location: str | None = None
    start: str | None = None  # "2023-04"
    end: str | None = None
    current: bool = False
    bullets: list[Bullet] = []


class Project(BaseModel):
    id: str
    name: str
    link: str | None = None
    tech: list[str] = []
    bullets: list[Bullet] = []


class Education(BaseModel):
    id: str
    degree: str
    school: str
    start: str | None = None
    end: str | None = None
    grade: str | None = None


class ResumeData(BaseModel):
    basics: Basics
    summary: str = ""
    skills: list[SkillGroup] = []
    experience: list[Experience] = []
    projects: list[Project] = []
    education: list[Education] = []
```

**File:** `app/schemas/profile.py`

```python
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.resume_data import ResumeData


class ProfileUpdate(BaseModel):
    data: ResumeData


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    data: ResumeData
    updated_at: datetime
```

**File:** `app/api/routers/profile.py`

```python
from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.models import Profile
from app.schemas.profile import ProfileOut, ProfileUpdate

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
def get_profile(user: CurrentUser, db: DbSession):
    return db.scalar(select(Profile).where(Profile.user_id == user.id))


@router.put("", response_model=ProfileOut)
def update_profile(body: ProfileUpdate, user: CurrentUser, db: DbSession):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    profile.data = body.data.model_dump(mode="json")  # always assign a NEW dict
    db.commit()
    db.refresh(profile)  # reload updated_at from the DB
    return profile
```

**Update `register` in `auth.py`** so every new user gets an empty profile in the **same** commit:

```python
from app.models import Profile, User
from app.schemas.resume_data import Basics, ResumeData

@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: DbSession):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(name=body.name, email=email, hashed_password=hash_password(body.password))
    db.add(user)
    db.flush()  # sends the INSERT so user.id exists, but doesn't commit yet

    empty = ResumeData(basics=Basics(name=user.name, email=user.email))
    db.add(Profile(user_id=user.id, data=empty.model_dump(mode="json")))

    db.commit()  # user + profile saved together
    return user
```

**Run:**

```powershell
alembic revision --autogenerate -m "create profiles"
alembic upgrade head
```

Add `profile` to `main.py` like Step 9.

**Check:** users you created before this step have no profile, so delete them in Neon (`DELETE FROM users;`). Register again → Profile page → fill it in → Save → reload. The data stays.

---

## Step 11 — Jobs (CRUD + search + pagination)

**File:** `app/models/job.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    company: Mapped[str] = mapped_column(String(200))
    location: Mapped[str | None] = mapped_column(String(200))  # "| None" → nullable column
    url: Mapped[str | None] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="saved")
    notes: Mapped[str | None] = mapped_column(Text)
    analysis: Mapped[dict | None] = mapped_column(JSONB)  # filled by AI in Phase 2
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

**File:** `app/schemas/job.py`

```python
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["saved", "applied", "interview", "offer", "rejected"]


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str | None = None
    url: str | None = None
    description: str = Field(min_length=1, max_length=20_000)
    status: Status = "saved"
    notes: str | None = None


class JobUpdate(BaseModel):
    # every field optional → the client sends only what changed
    title: str | None = Field(default=None, min_length=1, max_length=200)
    company: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = None
    url: str | None = None
    description: str | None = Field(default=None, min_length=1, max_length=20_000)
    status: Status | None = None
    notes: str | None = None


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    company: str
    location: str | None
    url: str | None
    description: str
    status: str
    notes: str | None
    analysis: dict | None
    created_at: datetime
    updated_at: datetime


class JobPage(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    size: int
    pages: int
```

**File:** `app/api/routers/jobs.py`

```python
import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response
from sqlalchemy import func, or_, select

from app.api.deps import CurrentUser, DbSession, get_owned_or_404
from app.models import Job
from app.schemas.job import JobCreate, JobOut, JobPage, JobUpdate

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobPage)
def list_jobs(
    user: CurrentUser,
    db: DbSession,
    search: str | None = None,
    status: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    query = select(Job).where(Job.user_id == user.id)  # only MY jobs
    if search:
        query = query.where(or_(Job.title.ilike(f"%{search}%"), Job.company.ilike(f"%{search}%")))
    if status:
        query = query.where(Job.status == status)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Job.created_at.desc()).offset((page - 1) * size).limit(size)).all()
    return JobPage(items=items, total=total, page=page, size=size, pages=(total + size - 1) // size)


@router.post("", response_model=JobOut, status_code=201)
def create_job(body: JobCreate, user: CurrentUser, db: DbSession):
    job = Job(**body.model_dump(), user_id=user.id)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return get_owned_or_404(db, Job, job_id, user)


@router.patch("/{job_id}", response_model=JobOut)
def update_job(job_id: uuid.UUID, body: JobUpdate, user: CurrentUser, db: DbSession):
    job = get_owned_or_404(db, Job, job_id, user)
    for field, value in body.model_dump(exclude_unset=True).items():  # only fields the client sent
        setattr(job, field, value)
    db.commit()
    db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: uuid.UUID, user: CurrentUser, db: DbSession):
    job = get_owned_or_404(db, Job, job_id, user)
    db.delete(job)
    db.commit()
    return Response(status_code=204)
```

- `select(Job).where(Job.user_id == user.id)`: every list starts with **my** rows only
- `ilike` = case-insensitive search
- `offset/limit` = pagination; `pages = ceil(total / size)`
- `exclude_unset=True` = update only the fields the client sent

Add `from app.models.job import Job` to `models/__init__.py`, add `jobs` to `main.py`, then run `alembic revision --autogenerate -m "create jobs"` and `alembic upgrade head`.

**Check:** Jobs page → add, open, edit, change status, search, delete.

---

## Step 12 — Resumes + versions

**What:** a resume starts as a copy of the profile. Every Save creates a new version, so old versions can be opened.

**File:** `app/models/resume.py`

```python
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
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # SET NULL → deleting a job keeps the resume
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200))
    data: Mapped[dict] = mapped_column(JSONB)
    current_version: Mapped[int] = mapped_column(default=1)
    match_report: Mapped[dict | None] = mapped_column(JSONB)  # Phase 2
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    job: Mapped[Job | None] = relationship()

    @property
    def job_title(self) -> str | None:
        return self.job.title if self.job else None


class ResumeVersion(Base):
    __tablename__ = "resume_versions"
    __table_args__ = (UniqueConstraint("resume_id", "version_no"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    version_no: Mapped[int]
    data: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

**File:** `app/schemas/resume.py`

```python
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.resume_data import ResumeData


class ResumeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    job_id: uuid.UUID | None = None


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    data: ResumeData


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    job_id: uuid.UUID | None
    job_title: str | None  # comes from the Resume.job_title property
    current_version: int
    data: ResumeData
    match_report: dict | None
    updated_at: datetime


class ResumePage(BaseModel):
    items: list[ResumeOut]
    total: int
    page: int
    size: int
    pages: int


class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_no: int
    created_at: datetime


class VersionDetail(VersionOut):
    data: ResumeData
```

**File:** `app/api/routers/resumes.py`

```python
import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, get_owned_or_404
from app.models import Job, Profile, Resume, ResumeVersion
from app.schemas.resume import ResumeCreate, ResumeOut, ResumePage, ResumeUpdate, VersionDetail, VersionOut

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.get("", response_model=ResumePage)
def list_resumes(
    user: CurrentUser,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    query = select(Resume).where(Resume.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Resume.updated_at.desc()).offset((page - 1) * size).limit(size)).all()
    return ResumePage(items=items, total=total, page=page, size=size, pages=(total + size - 1) // size)


@router.post("", response_model=ResumeOut, status_code=201)
def create_resume(body: ResumeCreate, user: CurrentUser, db: DbSession):
    if body.job_id:
        get_owned_or_404(db, Job, body.job_id, user)  # you can only link YOUR job

    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    resume = Resume(user_id=user.id, job_id=body.job_id, title=body.title, data=profile.data)
    db.add(resume)
    db.flush()  # resume.id now exists
    db.add(ResumeVersion(resume_id=resume.id, version_no=1, data=profile.data))
    db.commit()
    db.refresh(resume)
    return resume


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return get_owned_or_404(db, Resume, resume_id, user)


@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume(resume_id: uuid.UUID, body: ResumeUpdate, user: CurrentUser, db: DbSession):
    resume = get_owned_or_404(db, Resume, resume_id, user)
    data = body.data.model_dump(mode="json")

    # Save = update the resume AND add a version row, in ONE commit
    resume.current_version += 1
    resume.data = data
    if body.title:
        resume.title = body.title
    db.add(ResumeVersion(resume_id=resume.id, version_no=resume.current_version, data=data))
    db.commit()
    db.refresh(resume)
    return resume


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    resume = get_owned_or_404(db, Resume, resume_id, user)
    db.delete(resume)
    db.commit()
    return Response(status_code=204)


@router.get("/{resume_id}/versions", response_model=list[VersionOut])
def list_versions(resume_id: uuid.UUID, user: CurrentUser, db: DbSession):
    get_owned_or_404(db, Resume, resume_id, user)  # check ownership first
    query = (
        select(ResumeVersion)
        .where(ResumeVersion.resume_id == resume_id)
        .order_by(ResumeVersion.version_no.desc())
    )
    return db.scalars(query).all()


@router.get("/{resume_id}/versions/{version_no}", response_model=VersionDetail)
def get_version(resume_id: uuid.UUID, version_no: int, user: CurrentUser, db: DbSession):
    get_owned_or_404(db, Resume, resume_id, user)
    version = db.scalar(
        select(ResumeVersion).where(ResumeVersion.resume_id == resume_id, ResumeVersion.version_no == version_no)
    )
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    return version
```

**Final `app/models/__init__.py`:**

```python
# Import every model here, so Alembic can see all tables.
from app.models.job import Job
from app.models.profile import Profile
from app.models.resume import Resume, ResumeVersion
from app.models.user import User

__all__ = ["User", "Profile", "Job", "Resume", "ResumeVersion"]
```

**Final `app/main.py`:**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import auth, jobs, profile, resumes, users
from app.core.config import settings

app = FastAPI(title="AI Job Assistant")

# Allow the React app (another origin) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth.router, users.router, profile.router, jobs.router, resumes.router):
    app.include_router(router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
```

Run `alembic revision --autogenerate -m "create resumes"` and `alembic upgrade head`.

**Check:** Resumes → create → edit → Save twice → the version dropdown shows v1, v2 → open v1 → old content. **Download PDF** opens the browser's print dialog → "Save as PDF".

---

## Step 13 — Tests

**What:** pytest calls the API like the React app does, on the **test** database.

**File:** `tests/__init__.py`: empty.

**File:** `tests/conftest.py`: shared setup.

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.db import Base
from app.main import app

# Tests use a SEPARATE database (Neon "test" branch), never your dev data
engine = create_engine(settings.TEST_DATABASE_URL)
TestSession = sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def fresh_tables():
    Base.metadata.create_all(engine)  # empty tables before each test
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    def get_test_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_test_db  # swap the real DB for the test DB
    yield TestClient(app)
    app.dependency_overrides.clear()


def signup(client, email):
    """Register + log in. Returns the Authorization header."""
    client.post("/api/v1/auth/register", json={"name": "Test", "email": email, "password": "secret123"})
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}
```

**File:** `tests/test_auth.py`

```python
from tests.conftest import signup


def test_register_and_me(client):
    res = client.post("/api/v1/auth/register", json={"name": "Ajay", "email": "a@x.com", "password": "secret123"})
    assert res.status_code == 201
    assert "hashed_password" not in res.json()

    headers = signup(client, "b@x.com")
    assert client.get("/api/v1/auth/me", headers=headers).json()["email"] == "b@x.com"


def test_duplicate_email(client):
    signup(client, "a@x.com")
    res = client.post("/api/v1/auth/register", json={"name": "A", "email": "a@x.com", "password": "secret123"})
    assert res.status_code == 409


def test_wrong_password(client):
    signup(client, "a@x.com")
    res = client.post("/api/v1/auth/login", json={"email": "a@x.com", "password": "wrongpass"})
    assert res.status_code == 401


def test_no_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
```

**File:** `tests/test_isolation.py`: the most important test. User B must never see user A's data.

```python
from tests.conftest import signup

JOB = {"title": "Dev", "company": "Acme", "description": "Build things"}


def test_user_b_cannot_see_user_a_job(client):
    a = signup(client, "a@x.com")
    b = signup(client, "b@x.com")
    job_id = client.post("/api/v1/jobs", json=JOB, headers=a).json()["id"]

    assert client.get(f"/api/v1/jobs/{job_id}", headers=b).status_code == 404
    assert client.delete(f"/api/v1/jobs/{job_id}", headers=b).status_code == 404
    assert client.get("/api/v1/jobs", headers=b).json()["total"] == 0


def test_user_b_cannot_see_user_a_resume(client):
    a = signup(client, "a@x.com")
    b = signup(client, "b@x.com")
    resume_id = client.post("/api/v1/resumes", json={"title": "CV"}, headers=a).json()["id"]

    assert client.get(f"/api/v1/resumes/{resume_id}", headers=b).status_code == 404
    assert client.get(f"/api/v1/resumes/{resume_id}/versions", headers=b).status_code == 404
```

**File:** `tests/test_jobs_resumes.py`

```python
from tests.conftest import signup

JOB = {"title": "Dev", "company": "Acme", "description": "Build things"}


def test_jobs_pagination_and_search(client):
    h = signup(client, "a@x.com")
    for i in range(15):
        client.post("/api/v1/jobs", json={**JOB, "title": f"Dev {i}"}, headers=h)

    page2 = client.get("/api/v1/jobs?page=2&size=10", headers=h).json()
    assert page2["total"] == 15 and page2["pages"] == 2 and len(page2["items"]) == 5
    assert client.get("/api/v1/jobs?search=dev 1", headers=h).json()["total"] == 6  # "Dev 1", "Dev 10".."Dev 14"


def test_resume_versions(client):
    h = signup(client, "a@x.com")
    resume = client.post("/api/v1/resumes", json={"title": "CV"}, headers=h).json()
    assert resume["current_version"] == 1

    data = resume["data"]
    data["summary"] = "New summary"
    updated = client.put(f"/api/v1/resumes/{resume['id']}", json={"data": data}, headers=h).json()
    assert updated["current_version"] == 2

    versions = client.get(f"/api/v1/resumes/{resume['id']}/versions", headers=h).json()
    assert [v["version_no"] for v in versions] == [2, 1]
```

**Run:**

```powershell
pytest -v
```

---

## Step 14 — Deploy (free)

**Backend → Render** (render.com → New → Web Service → your GitHub repo):

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Env vars | `DATABASE_URL` (Neon **main** branch), `SECRET_KEY` (a new one), `CORS_ORIGINS=["https://<your-app>.vercel.app"]` |

**Frontend → Vercel:** root directory `frontend`, env `VITE_API_URL=https://<your-render-app>.onrender.com/api/v1`.

The free Render server sleeps after 15 minutes idle, so the first request takes about 50 seconds.

---

## Done ✅

- Register / login / settings work
- Profile saves
- Jobs: add, edit, search, pages, delete
- Resumes: create, edit, versions, PDF
- `pytest` passes
- Deployed

Next: [phase2-ai.md](phase2-ai.md)
