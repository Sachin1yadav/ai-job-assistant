# START HERE. `fastapi dev app/main.py` runs this file.

# .\.venv\Scripts\Activate.ps1
# fastapi dev app/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.routers import auth, jobs, profile, resume
from app.core.config import settings
from app.core.db import engine

app = FastAPI(title="AI Job Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Plug in the routers. Every URL starts with /api/v1. New router? Add a line here.
app.include_router(auth.router, prefix="/api/v1")
app.include_router(profile.router, prefix="/api/v1")
app.include_router(jobs.router,prefix='/api/v1')
app.include_router(resume.router, prefix="/api/v1")


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
