"""One place that talks to the LLM.

Why one file? If we switch provider later (Groq -> OpenAI -> Gemini), only this file changes.
Everything else calls ask_json() or get_llm() and doesn't care who the provider is.

Tools used:
- LangChain (`langchain_groq.ChatGroq`): a standard wrapper around LLM APIs. Every provider
  gets the same `.invoke()` method, plus helpers like `.with_structured_output()`.
- Groq: hosts open-source models (OpenAI's gpt-oss) on very fast hardware, free tier.
"""

import logging
from functools import lru_cache
from typing import TypeVar

import groq
from langchain_groq import ChatGroq
from pydantic import BaseModel, ValidationError

from app.core.config import settings

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class AIError(Exception):
    """Something went wrong with the AI provider. main.py turns this into a clean HTTP error."""

    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@lru_cache  # build each client once and reuse it (like a singleton)
def get_llm(fast: bool = False, effort: str = "low", temperature: float = 0.2) -> ChatGroq:
    """
    fast=True  -> small model (gpt-oss-20b): extraction, simple tasks
    fast=False -> big model (gpt-oss-120b): reasoning and writing

    effort: gpt-oss models "think" before answering. More thinking = better answers, but
    thinking tokens count against our free limit (8,000 tokens/minute), so we keep it low
    except where quality really matters (writing the resume).
    """
    if not settings.GROQ_API_KEY:
        raise AIError("AI is not configured: add GROQ_API_KEY to the backend .env file")
    return ChatGroq(
        model=settings.LLM_FAST_MODEL if fast else settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=temperature,  # low = less random. Good for facts, still a bit of variety
        reasoning_effort=effort,
        max_retries=3,  # retries with backoff on rate limits / network blips
        timeout=60,
    )


def ask_json(schema: type[T], system: str, user: str, *, fast: bool = False, effort: str = "low") -> T:
    """Ask the LLM and get back a validated Pydantic object ("structured output").

    Instead of parsing free text, we send the JSON schema of `schema` to the model and it must
    answer in exactly that shape. Pydantic then checks every field. If the model returns broken
    JSON (rare), we try once more before giving up.
    """
    llm = get_llm(fast=fast, effort=effort).with_structured_output(schema, method="json_schema")
    messages = [("system", system), ("user", user)]
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            result = llm.invoke(messages)
            if result is not None:
                return result
        except (ValidationError, ValueError, groq.BadRequestError) as e:
            # BadRequestError here usually means "model output didn't match the schema"
            last_error = e
            log.warning("Structured output failed (attempt %s): %s", attempt + 1, str(e)[:200])
        except groq.RateLimitError as e:
            raise AIError("The AI is busy (free tier limit). Please try again in a minute.", 429) from e
        except groq.APIError as e:
            raise AIError(f"AI provider error: {str(e)[:150]}") from e
    raise AIError(f"The AI returned an invalid answer. Please try again. ({str(last_error)[:120]})", 502)


def ask_text(system: str, user: str, *, fast: bool = False, effort: str = "low", temperature: float = 0.4) -> str:
    """Ask the LLM for plain text (e.g. a cover letter)."""
    try:
        response = get_llm(fast=fast, effort=effort, temperature=temperature).invoke(
            [("system", system), ("user", user)]
        )
    except groq.RateLimitError as e:
        raise AIError("The AI is busy (free tier limit). Please try again in a minute.", 429) from e
    except groq.APIError as e:
        raise AIError(f"AI provider error: {str(e)[:150]}") from e
    return str(response.content).strip()
