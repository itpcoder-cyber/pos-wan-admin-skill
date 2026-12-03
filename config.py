"""Configuration settings for pos-wan-admin-skill."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "pos-wan-admin-skill"
    PORT: int = 8000

    # ISLI Core internal JWT verification
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"

    # pos.wan.ma backend connection & SaaS Admin service account
    POS_API_BASE_URL: str = "https://pos.wan.ma/api/v1"
    POS_ADMIN_USERNAME: str = ""
    POS_ADMIN_PASSWORD: str = ""
    BACKEND_TIMEOUT: float = 30.0


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
