"""Reusable security, password hashing, and JWT token management service."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Union
import bcrypt
from jose import jwt

from core.config import settings


class SecurityManager:
    """Encapsulates password hashing and JWT access/refresh token lifecycle."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 15,
        refresh_token_expire_days: int = 7,
    ) -> None:
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a plaintext password against a bcrypt hash."""
        if not plain_password or not hashed_password:
            return False
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )

    @staticmethod
    def get_password_hash(password: str) -> str:
        """Hash a plaintext password using bcrypt with a fresh salt."""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def create_token(self, subject: Union[str, Any], token_type: str, expires_delta: timedelta) -> str:
        """Generate a signed JWT token with explicit expiration and type claim."""
        expire = datetime.now(timezone.utc) + expires_delta
        payload = {"exp": expire, "sub": str(subject), "type": token_type}
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def create_access_token(self, subject: Union[str, Any]) -> str:
        """Create a short-lived JWT access token."""
        return self.create_token(
            subject=subject,
            token_type="access",
            expires_delta=timedelta(minutes=self.access_token_expire_minutes),
        )

    def create_refresh_token(self, subject: Union[str, Any]) -> str:
        """Create a long-lived JWT refresh token."""
        return self.create_token(
            subject=subject,
            token_type="refresh",
            expires_delta=timedelta(days=self.refresh_token_expire_days),
        )

    def decode_token(self, token: str, expected_type: str | None = None) -> Dict[str, Any]:
        """Decode and validate a JWT token, optionally enforcing its token type."""
        payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
        if expected_type and payload.get("type") != expected_type:
            raise ValueError(f"Invalid token type: expected {expected_type}")
        return payload


security_manager = SecurityManager(
    secret_key=settings.jwt_secret_key,
    algorithm=settings.jwt_algorithm,
    access_token_expire_minutes=settings.access_token_expire_minutes,
    refresh_token_expire_days=settings.refresh_token_expire_days,
)

# Backward-compatible constants and functional helpers
SECRET_KEY = security_manager.secret_key
ALGORITHM = security_manager.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = security_manager.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = security_manager.refresh_token_expire_days


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return security_manager.verify_password(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return security_manager.get_password_hash(password)


def create_access_token(subject: Union[str, Any]) -> str:
    return security_manager.create_access_token(subject)


def create_refresh_token(subject: Union[str, Any]) -> str:
    return security_manager.create_refresh_token(subject)
