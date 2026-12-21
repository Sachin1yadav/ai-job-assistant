"""LLM client (Groq via LangChain). The only module that knows the provider."""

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
    """Provider failure, mapped to an HTTP error in main.py."""

    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@lru_cache
def get_llm(fast: bool = False, effort: str = "low", temperature: float = 0.2) -> ChatGroq:
    """Cached chat model. `effort` controls reasoning tokens, which count against the TPM limit."""
    if not settings.GROQ_API_KEY:
        raise AIError("AI is not configured: add GROQ_API_KEY to the backend .env file")
    return ChatGroq(
        model=settings.LLM_FAST_MODEL if fast else settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=temperature,
        reasoning_effort=effort,
        max_retries=3,
        timeout=60,
    )


def provider_error(e: groq.APIError) -> AIError:
    """User-facing error for a Groq failure. This demo runs on Groq's free tier, so limits are expected."""
    log.warning("Groq error: %s", str(e)[:300])
    if isinstance(e, groq.RateLimitError):
        if "per day" in str(e).lower():
            return AIError(
                "Today's free AI quota for this demo has been used up. Please try again later or tomorrow.", 429
            )
        return AIError("The AI is busy right now (free-tier rate limit). Please try again in about a minute.", 429)
    return AIError(
        "The AI service is temporarily unavailable. This demo uses a free AI tier, so short outages can happen. "
        "Please try again in a minute.",
        503,
    )


def ask_json(schema: type[T], system: str, user: str, *, fast: bool = False, effort: str = "low") -> T:
    """Structured output validated against `schema`; one retry on invalid output."""
    llm = get_llm(fast=fast, effort=effort).with_structured_output(schema, method="json_schema")
    messages = [("system", system), ("user", user)]
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            result = llm.invoke(messages)
            if result is not None:
                return result
        except (ValidationError, ValueError, groq.BadRequestError) as e:
            # BadRequestError: output didn't match the schema
            last_error = e
            log.warning("Structured output failed (attempt %s): %s", attempt + 1, str(e)[:200])
        except groq.APIError as e:
            raise provider_error(e) from e
    log.warning("Giving up on structured output: %s", str(last_error)[:300])
    raise AIError("The AI gave an incomplete answer, which happens occasionally with free models. Please try again.", 502)


def ask_text(system: str, user: str, *, fast: bool = False, effort: str = "low", temperature: float = 0.4) -> str:
    """Plain-text completion."""
    try:
        response = get_llm(fast=fast, effort=effort, temperature=temperature).invoke(
            [("system", system), ("user", user)]
        )
    except groq.APIError as e:
        raise provider_error(e) from e
    return str(response.content).strip()
