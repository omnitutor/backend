from __future__ import annotations

import logging
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        frozen=True,
    )

    # ── App ───────────────────────────────────────────────────────────────────
    APP_ENV: str = "development"
    APP_NAME: str = "OmniTutor"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    WS_BASE_URL: str | None = None

    # ── external integrations ────────────────────────────────────────────────
    GEMINI_API_KEY: str = Field(default="")
    GCP_PROJECT_ID: str = Field(default="")
    
    # ── Security & DB ────────────────────────────────────────────────────────
    SECRET_KEY: str = "insecure-dev-secret-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:54322/postgres"
    DIRECT_URL: str = Field(default="")

    # ── Supabase ──────────────────────────────────────────────────────────────
    SUPABASE_URL: str = "http://localhost:54321"
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # ── Redis (Rate Limiting / WS) ───────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── CORS ──────────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: str | tuple[str, ...] = ("http://localhost:3000", "http://localhost:5173", "https://omnitutor.lovable.app")

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_origins(cls, v: str | list[str] | tuple[str, ...]) -> tuple[str, ...] | str:
        if isinstance(v, str):
            return tuple(origin.strip() for origin in v.split(",") if origin.strip())
        if isinstance(v, list):
            return tuple(v)
        return v

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def log_level(self) -> int:
        return logging.getLevelNamesMapping().get(self.LOG_LEVEL.upper(), logging.INFO)


@lru_cache()
def get_settings() -> Settings:
    return Settings()
