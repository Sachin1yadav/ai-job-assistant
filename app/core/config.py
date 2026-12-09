# Settings: reads values from the .env file (like process.env / import.meta.env in frontend).
# Use it anywhere with:  from app.core.config import settings
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str  # required: app won't start if missing from .env
    SECRET_KEY: str  # used to sign login tokens (JWT)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]  # the React app's URL
    TEST_DATABASE_URL: str | None = None  # used by pytest only


settings = Settings()
