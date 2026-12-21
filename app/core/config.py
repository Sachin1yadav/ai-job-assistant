"""Application settings from environment variables / .env."""

import json
from typing import Annotated

from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Export .env to os.environ for libraries that read it directly (e.g. LangSmith tracing).
load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str
    SECRET_KEY: str  # JWT signing key
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    # Comma-separated URLs or a JSON list.
    CORS_ORIGINS: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    TEST_DATABASE_URL: str | None = None

    # AI
    GROQ_API_KEY: str = ""
    # Large model for reasoning/writing, small one for extraction (rate limits are per model).
    LLM_MODEL: str = "openai/gpt-oss-120b"
    LLM_FAST_MODEL: str = "openai/gpt-oss-20b"
    PROMPT_GUARD_MODEL: str = "meta-llama/llama-prompt-guard-2-86m"

    # Local embedding model; dimensions must match the pgvector column.
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSIONS: int = 384

    AI_DAILY_LIMIT: int = 30

    # Set automatically by Render; enables the keep-alive self-ping.
    RENDER_EXTERNAL_URL: str | None = None


    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_origins(cls, value):
        if isinstance(value, str):
            value = value.strip()
            items = json.loads(value) if value.startswith("[") else value.split(",")
            return [str(v).strip().strip("'\"").rstrip("/") for v in items if str(v).strip()]
        return value


settings = Settings()
