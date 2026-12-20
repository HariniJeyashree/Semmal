"""Reusable SQLModel/SQLAlchemy database connection and schema lifecycle manager."""

import logging
from typing import Generator
from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from core.config import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages SQL engine normalization, schema bootstrap, and request sessions."""

    def __init__(self, database_url: str | None = None, echo: bool = False) -> None:
        self.database_url = self.normalize_database_url(database_url)
        connect_args = {"check_same_thread": False} if self.database_url.startswith("sqlite") else {}
        self.engine = create_engine(
            self.database_url,
            echo=echo,
            pool_pre_ping=True,
            pool_recycle=300,
            connect_args=connect_args,
        )

    @staticmethod
    def normalize_database_url(raw_url: str | None) -> str:
        """Normalize Postgres/SQLite URLs for SQLAlchemy driver compatibility."""
        if not raw_url:
            return "sqlite:///./ai_recruiter.db"
        if raw_url.startswith("postgres://"):
            return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
        if raw_url.startswith("postgresql://"):
            try:
                import psycopg  # noqa: F401
            except ImportError:
                return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return raw_url

    def init_db(self) -> None:
        """Create tables if missing and apply safe additive column upgrades for SQLite."""
        # Import models so SQLModel metadata registers all tables before create_all.
        import models.schema  # noqa: F401

        SQLModel.metadata.create_all(self.engine)
        if self.database_url.startswith("sqlite"):
            self._ensure_sqlite_user_columns()

    def _ensure_sqlite_user_columns(self) -> None:
        """Ensure additive User onboarding columns exist on pre-existing SQLite databases."""
        expected_columns = {
            "full_name": "TEXT",
            "role_mode": "TEXT NOT NULL DEFAULT 'candidate'",
            "target_role": "TEXT",
            "experience_level": "TEXT NOT NULL DEFAULT 'Mid-Level'",
            "onboarding_completed": "BOOLEAN NOT NULL DEFAULT 0",
        }
        try:
            inspector = inspect(self.engine)
            if not inspector.has_table("user"):
                return
            existing = {col["name"] for col in inspector.get_columns("user")}
            with self.engine.begin() as conn:
                for col_name, col_def in expected_columns.items():
                    if col_name not in existing:
                        conn.execute(text(f"ALTER TABLE user ADD COLUMN {col_name} {col_def}"))
        except Exception as exc:
            logger.warning("SQLite additive column check skipped: %s", exc)

    def get_session(self) -> Generator[Session, None, None]:
        """Yield a scoped SQLModel database session."""
        with Session(self.engine) as session:
            yield session


db_manager = DatabaseManager(database_url=settings.database_url, echo=settings.sql_echo)

# Backward-compatible module-level exports
DATABASE_URL = db_manager.database_url
engine = db_manager.engine


def init_db() -> None:
    db_manager.init_db()


def get_session() -> Generator[Session, None, None]:
    return db_manager.get_session()
