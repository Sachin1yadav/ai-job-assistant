# AI endpoints (Phase 2). Each one: check the job is MINE -> count it in the daily limit -> run the AI.
# The AI logic itself lives in app/ai/. These functions only handle HTTP + database.
import json
import logging
import uuid
from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.ai import coach
from app.ai.cover_letter import write_cover_letter
from app.ai.llm import AIError
from app.ai.quota import refund_ai_quota, usage_today, use_ai_quota
from app.ai.tailor_graph import run_analysis, run_tailoring, stream_pipeline
from app.api.ai_helpers import ai_action
from app.api.deps import CurrentUser, DbSession, get_owned_or_404
from app.core.db import SessionLocal
from app.models import ChatMessage, Job, Resume, ResumeVersion, User
from app.schemas.resume import ResumeOut
from app.schemas.resume_data import ResumeData
from app.services.profile_service import get_or_create_profile

log = logging.getLogger(__name__)
router = APIRouter(tags=["ai"])


def load_profile(db, user: User) -> ResumeData:
    profile = ResumeData.model_validate(get_or_create_profile(db, user).data)
    if not (profile.experience or profile.projects or profile.skills):
        raise HTTPException(status_code=400, detail="Your profile is empty. Fill it in (or import a PDF) first.")
    return profile


def save_tailored(db: Session, user_id: uuid.UUID, job: Job, resume_data: ResumeData, report: dict) -> Resume:
    """Save the AI resume as a NEW resume (version 1) linked to the job. The job keeps the plain report."""
    data = resume_data.model_dump(mode="json")
    job.analysis = {k: v for k, v in report.items() if k != "tailoring"}
    resume = Resume(user_id=user_id, job_id=job.id, title=f"{job.title} — {job.company} (AI)", data=data, match_report=report)
    db.add(resume)
    db.flush()
    db.add(ResumeVersion(resume_id=resume.id, version_no=1, data=data))
    db.commit()
    db.refresh(resume)
    return resume


# ---------- Match report ----------

@router.post("/jobs/{job_id}/analyze")
def analyze_job(job_id: uuid.UUID, user: CurrentUser, db: DbSession) -> dict:
    """Score + strengths + weaknesses + missing skills + tips. Saved on the job."""
    job = get_owned_or_404(db, Job, job_id, user)
    profile = load_profile(db, user)
    with ai_action(db, user):
        report = run_analysis(db, user.id, job, profile)
    job.analysis = report
    db.commit()
    return report


# ---------- Tailored resume ----------

@router.post("/jobs/{job_id}/tailor", response_model=ResumeOut, status_code=201)
def tailor_resume(job_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """Run the full pipeline and save the result as a new resume."""
    job = get_owned_or_404(db, Job, job_id, user)
    profile = load_profile(db, user)
    with ai_action(db, user):
        resume_data, report = run_tailoring(db, user.id, job, profile)
    return save_tailored(db, user.id, job, resume_data, report)


# ---------- Same two actions, with live progress (used by the frontend) ----------

class RunIn(BaseModel):
    mode: Literal["analyze", "tailor"]


@router.post("/jobs/{job_id}/run")
def run_with_progress(job_id: uuid.UUID, body: RunIn, user: CurrentUser, db: DbSession):
    """Streams one JSON object per line (NDJSON) while the LangGraph pipeline runs:

        {"type": "step", "node": "analyze_jd"}
        {"type": "step", "node": "retrieve_evidence"}
        ...
        {"type": "done", "report": {...}}            (mode = analyze)
        {"type": "done", "resume_id": "..."}         (mode = tailor)
        {"type": "error", "detail": "..."}           (if something failed)
    """
    get_owned_or_404(db, Job, job_id, user)  # 404 if it's not my job
    profile = load_profile(db, user)
    use_ai_quota(db, user.id)  # checked BEFORE streaming starts, so a 429 is a normal HTTP error
    user_id = user.id

    def line(obj: dict) -> str:
        return json.dumps(obj) + "\n"

    def events():
        # The generator runs after the endpoint returned, so it uses its own DB session.
        with SessionLocal() as s:
            job_row = s.get(Job, job_id)
            try:
                final = None
                for kind, value in stream_pipeline(s, user_id, job_row, profile, body.mode):
                    if kind == "step":
                        yield line({"type": "step", "node": value})
                    else:
                        final = value
                if body.mode == "analyze":
                    job_row.analysis = final["report"]
                    s.commit()
                    yield line({"type": "done", "report": final["report"]})
                else:
                    resume = save_tailored(s, user_id, job_row, final["resume"], final["report"])
                    yield line({"type": "done", "resume_id": str(resume.id)})
            except AIError as e:
                s.rollback()
                refund_ai_quota(s, user_id)
                yield line({"type": "error", "detail": e.message})
            except Exception:
                log.exception("AI pipeline failed")
                s.rollback()
                refund_ai_quota(s, user_id)
                yield line({"type": "error", "detail": "Something went wrong while running the AI. Please try again."})

    return StreamingResponse(events(), media_type="application/x-ndjson")


# ---------- Cover letter ----------

class CoverLetterOut(BaseModel):
    cover_letter: str


@router.post("/jobs/{job_id}/cover-letter", response_model=CoverLetterOut)
def cover_letter(job_id: uuid.UUID, user: CurrentUser, db: DbSession):
    job = get_owned_or_404(db, Job, job_id, user)
    profile = load_profile(db, user)
    with ai_action(db, user):
        text = write_cover_letter(job, profile)
    job.cover_letter = text
    db.commit()
    return CoverLetterOut(cover_letter=text)


# ---------- Resume Coach chat ----------

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    job_id: uuid.UUID | None = None  # chat about one job, or a general chat


class ChatMessageOut(BaseModel):
    role: str
    content: str


class ChatOut(BaseModel):
    answer: str
    tools_used: list[str]  # shown in the UI ("looked at: your profile, job details")


@router.get("/coach/messages", response_model=list[ChatMessageOut])
def get_messages(user: CurrentUser, db: DbSession, job_id: uuid.UUID | None = None):
    if job_id:
        get_owned_or_404(db, Job, job_id, user)
    return coach.history(db, user.id, job_id)


@router.post("/coach/messages", response_model=ChatOut)
def send_message(body: ChatIn, user: CurrentUser, db: DbSession):
    job = get_owned_or_404(db, Job, body.job_id, user) if body.job_id else None
    with ai_action(db, user):
        answer, tools_used = coach.chat(db, user.id, body.message.strip(), job)
    return ChatOut(answer=answer, tools_used=tools_used)


@router.delete("/coach/messages", status_code=204)
def clear_messages(user: CurrentUser, db: DbSession, job_id: uuid.UUID | None = None):
    condition = ChatMessage.job_id == job_id if job_id else ChatMessage.job_id.is_(None)
    db.execute(delete(ChatMessage).where(ChatMessage.user_id == user.id, condition))
    db.commit()
    return Response(status_code=204)


# ---------- Usage ----------

@router.get("/ai/usage")
def ai_usage(user: CurrentUser, db: DbSession) -> dict:
    """How many AI actions are left today (shown in the navbar)."""
    return usage_today(db, user.id)
