"""Prompt-injection defense: tag-wrapping of untrusted text and Prompt Guard scoring.

Scores are reported, not enforced; the output guardrail is the hard control.
"""

import logging

import groq

from app.core.config import settings

log = logging.getLogger(__name__)

INJECTION_THRESHOLD = 0.9
_CHUNK_CHARS = 1500  # Prompt Guard context is ~512 tokens
_MAX_CHUNKS = 4  # each chunk is one API request


def wrap(tag: str, text: str) -> str:
    """Wrap untrusted text in tags, stripping any embedded tags so it can't escape."""
    clean = (text or "").replace(f"</{tag}>", "").replace(f"<{tag}>", "")
    return f"<{tag}>\n{clean.strip()}\n</{tag}>"


def injection_score(text: str) -> float | None:
    """Max injection score (0..1) across chunks, or None if the check failed."""
    if not settings.GROQ_API_KEY or not text.strip():
        return None
    client = groq.Groq(api_key=settings.GROQ_API_KEY, max_retries=1, timeout=15)
    chunks = [text[i : i + _CHUNK_CHARS] for i in range(0, len(text), _CHUNK_CHARS)][:_MAX_CHUNKS]
    scores = []
    try:
        for chunk in chunks:
            response = client.chat.completions.create(
                model=settings.PROMPT_GUARD_MODEL, messages=[{"role": "user", "content": chunk}]
            )
            scores.append(float(response.choices[0].message.content))
    except Exception as e:  # noqa: BLE001 - the safety check must never break the pipeline
        log.warning("Prompt Guard check skipped: %s", str(e)[:150])
        return None
    return round(max(scores), 3) if scores else None
