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
        except groq.RateLimitError as e:
            raise AIError("The AI is busy (free tier limit). Please try again in a minute.", 429) from e
        except groq.APIError as e:
            raise AIError(f"AI provider error: {str(e)[:150]}") from e
    raise AIError(f"The AI returned an invalid answer. Please try again. ({str(last_error)[:120]})", 502)


def ask_text(system: str, user: str, *, fast: bool = False, effort: str = "low", temperature: float = 0.4) -> str:
    """Plain-text completion."""
    try:
        response = get_llm(fast=fast, effort=effort, temperature=temperature).invoke(
            [("system", system), ("user", user)]
        )
    except groq.RateLimitError as e:
        raise AIError("The AI is busy (free tier limit). Please try again in a minute.", 429) from e
    except groq.APIError as e:
        raise AIError(f"AI provider error: {str(e)[:150]}") from e
    return str(response.content).strip()
