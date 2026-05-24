"""
Application configuration loaded from environment variables via pydantic-settings.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Target GitLab instance
    GITLAB_TARGET_URL: str
    GITLAB_TARGET_TOKEN: str
    GITLAB_TARGET_PROJECT_ID: int

    # Webhook signing token (whsec_-prefixed base64 key from GitLab webhook settings)
    GITLAB_SIGNING_SECRET: str


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance. Cache is invalidated in tests via cache_clear()."""
    return Settings()
