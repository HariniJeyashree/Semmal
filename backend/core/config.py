"""Centralized, reusable application configuration settings."""

import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AppSettings:
    """Immutable settings container loaded from environment variables."""

    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    database_url: str | None = None
    jwt_secret_key: str = "change-this-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False
    sql_echo: bool = False
    max_upload_bytes: int = 10 * 1024 * 1024
    cors_origins: List[str] = field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://10.100.143.56:3000",
        ]
    )

    @classmethod
    def from_env(cls) -> "AppSettings":
        """Create an AppSettings instance from current environment variables."""
        raw_origins = os.getenv("CORS_ORIGINS", "")
        cors_origins = (
            [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
            if raw_origins
            else [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
                "http://10.100.143.56:3000",
            ]
        )
        max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "10"))
        return cls(
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            groq_api_key=os.getenv("GROQ_API_KEY"),
            database_url=os.getenv("DATABASE_URL"),
            jwt_secret_key=os.getenv("JWT_SECRET_KEY", "change-this-in-production"),
            jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")),
            refresh_token_expire_days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")),
            cookie_secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
            sql_echo=os.getenv("SQL_ECHO", "false").lower() == "true",
            max_upload_bytes=max_upload_mb * 1024 * 1024,
            cors_origins=cors_origins,
        )


settings = AppSettings.from_env()

# Backward-compatible module-level exports
GEMINI_API_KEY = settings.gemini_api_key
GROQ_API_KEY = settings.groq_api_key
