# Settings: reads values from the .env file (like process.env / import.meta.env in frontend).
# Use it anywhere with:  from app.core.config import settings
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Also put .env values into os.environ. Settings below doesn't need this, but libraries that read
# os.environ directly do, e.g. LangSmith tracing (LANGSMITH_TRACING / LANGSMITH_API_KEY).
load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str  # required: app won't start if missing from .env
    SECRET_KEY: str  # used to sign login tokens (JWT)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]  # the React app's URL
    TEST_DATABASE_URL: str | None = None  # used by pytest only

    # ---------------- Phase 2: AI ----------------
    # Groq runs open-source LLMs very fast, with a free tier. Key: https://console.groq.com/keys
    GROQ_API_KEY: str = ""
    # Two models: a big one for thinking/writing, a small one for simple extraction.
    # Free tier = ~100 requests/day per model, so splitting the work doubles our budget.
    LLM_MODEL: str = "openai/gpt-oss-120b"
    LLM_FAST_MODEL: str = "openai/gpt-oss-20b"
    # Classifier that scores text 0..1 for "prompt injection" (someone hiding instructions in a JD).
    PROMPT_GUARD_MODEL: str = "meta-llama/llama-prompt-guard-2-86m"

    # Embeddings run LOCALLY (free, no API limits). 384 numbers per text.
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSIONS: int = 384

    # Max AI actions per user per day, so one user can't burn the whole free quota.
    AI_DAILY_LIMIT: int = 30


settings = Settings()
