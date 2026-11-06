"""
app/config.py
=============
Application configuration using Pydantic Settings.
Reads environment variables from system environment or .env file.
"""

from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Global application settings and environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # General Application Settings
    APP_NAME: str = "AMR Sentinel"
    APP_ENV: str = "development"
    APP_DEBUG: bool = False
    API_V1_STR: str = "/api/v1"
    PROJECT_VERSION: str = "1.0.0"

    # Server Binding
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database URLs
    # Async URL for FastAPI request sessions (PostgreSQL asyncpg / SQLite aiosqlite)
    DATABASE_URL: str = "sqlite+aiosqlite:///./amr_sentinel.db"
    # Synchronous URL for Alembic migrations and sync scripts
    DATABASE_SYNC_URL: str = "sqlite:///./amr_sentinel.db"

    # Dedicated PostgreSQL Test Database URLs (Milestone 9.5)
    TEST_DATABASE_URL: Optional[str] = None
    TEST_DATABASE_SYNC_URL: Optional[str] = None

    # Security & Cryptography
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-min-32-chars-long"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS Allowed Origins
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def is_sqlite(self) -> bool:
        """Helper to determine whether the active database is SQLite."""
        return "sqlite" in self.DATABASE_URL.lower()


settings = Settings()

