import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.ai.embeddings import warm_up_in_background
from app.ai.llm import AIError
from app.api.routers import ai, auth, jobs, profile, resume, users
from app.core.config import settings
from app.core.db import engine
from app.core.keep_alive import start_keep_alive

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    warm_up_in_background()
    start_keep_alive()
    yield


app = FastAPI(title="AI Job Assistant", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AIError)
def ai_error_handler(request: Request, exc: AIError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(profile.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(resume.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")


@app.get("/ping")
def ping():
    """Liveness check without a DB query (used by keep-alive, so Neon can still auto-suspend)."""
    return {"status": "ok"}


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected", "ai_configured": bool(settings.GROQ_API_KEY)}
