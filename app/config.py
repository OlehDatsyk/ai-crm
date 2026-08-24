"""Application configuration.

Settings are loaded from environment variables and an optional ``.env``
file at the project root. See ``.env.example`` for the full list of
supported variables.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Centralized application settings.

    Values are read from environment variables first, then from a
    ``.env`` file, then fall back to the defaults declared below.
    """

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "ai-crm"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_reload: bool = True
    secret_key: str = "insecure-dev-secret-change-me"

    # Database
    database_url: str = "sqlite:///./data/ai_crm.db"

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_max_output_tokens: int = 800

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def ai_enabled(self) -> bool:
        """Whether AI features can run (an API key has been configured)."""
        return bool(self.openai_api_key) and not self.openai_api_key.startswith(
            "sk-your-openai-api-key-here"
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` instance.

    Using ``lru_cache`` means the ``.env`` file and environment are only
    parsed once per process, and the same object is shared across the
    application (and easy to override in tests).
    """

    return Settings()
