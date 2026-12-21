"""PDF resume -> profile (ResumeData).

Steps: read the PDF text (pypdf) -> LLM turns it into JSON (structured output) -> code adds ids.
The result is NOT saved: the frontend shows it and the user reviews it, then clicks Save.
The file is read in memory and never stored.
"""

import uuid
from io import BytesIO

from pydantic import ValidationError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.ai import prompts
from app.ai.llm import AIError, ask_json
from app.ai.safety import INJECTION_THRESHOLD, injection_score, wrap
from app.ai.schemas import ParsedResume
from app.schemas.resume_data import Basics, ResumeData

MAX_PDF_BYTES = 3_000_000
MAX_TEXT_CHARS = 15_000  # ~4k tokens: enough for a 2-3 page resume, and keeps us under the rate limit


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def pdf_to_text(data: bytes) -> str:
    if len(data) > MAX_PDF_BYTES or not data.startswith(b"%PDF"):
        raise AIError("Please upload a PDF file (max 3 MB).", 400)
    try:
        reader = PdfReader(BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages[:5])
    except PdfReadError as e:
        raise AIError("Could not read this PDF. Is it password protected?", 400) from e
    if len(text.strip()) < 100:
        raise AIError("No text found in this PDF. Scanned/image PDFs are not supported yet.", 422)
    return text[:MAX_TEXT_CHARS]


def to_resume_data(parsed: ParsedResume) -> ResumeData:
    """Add ids (the frontend needs them as React keys, the AI pipeline uses them as source_ids)."""
    b = parsed.basics
    basics = {"name": b.name or "Your Name", "headline": b.headline, "phone": b.phone, "location": b.location,
              "links": [link.model_dump() for link in b.links if link.url]}
    try:
        Basics(name="x", email=b.email)  # keep the email only if it's a valid address
        basics["email"] = b.email
    except ValidationError:
        basics["email"] = None

    def bullets(items: list[str]) -> list[dict]:
        return [{"id": _id("b"), "text": t.strip(), "source_id": None} for t in items if t.strip()]

    return ResumeData.model_validate({
        "basics": basics,
        "summary": parsed.summary,
        "skills": [{"id": _id("sk"), "group": s.group, "items": s.items} for s in parsed.skills if s.items],
        "experience": [{**e.model_dump(exclude={"bullets"}), "id": _id("ex"), "bullets": bullets(e.bullets)} for e in parsed.experience],
        "projects": [{**p.model_dump(exclude={"bullets"}), "id": _id("pr"), "bullets": bullets(p.bullets)} for p in parsed.projects],
        "education": [{**ed.model_dump(), "id": _id("ed")} for ed in parsed.education],
    })


def parse_resume_pdf(data: bytes) -> tuple[ResumeData, list[str]]:
    """Returns (profile data, warnings to show the user)."""
    text = pdf_to_text(data)
    warnings = []
    score = injection_score(text)
    if score is not None and score >= INJECTION_THRESHOLD:
        warnings.append("This PDF contains text that looks like hidden instructions to an AI. Please review the result carefully.")
    parsed = ask_json(ParsedResume, prompts.PARSER, wrap("resume", text), fast=True)
    return to_resume_data(parsed), warnings
