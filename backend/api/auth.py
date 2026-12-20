"""Authentication, user profile, and onboarding API endpoints."""

from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError
from pydantic import BaseModel, EmailStr, field_validator
from sqlmodel import Session, select

from core.config import settings
from core.db import get_session
from core.dependencies import get_current_user
from core.limiter import limiter
from core.security import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    create_refresh_token,
    get_password_hash,
    security_manager,
    verify_password,
)
from models.schema import User

router = APIRouter(prefix="/auth", tags=["auth"])


def _validate_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long")
    return value


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

    @field_validator("password")
    @classmethod
    def password_length(cls, value: str) -> str:
        return _validate_password_strength(value)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    role_mode: str = "candidate"
    target_role: Optional[str] = None
    experience_level: str = "Mid-Level"
    onboarding_completed: bool = False


class OnboardingUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    role_mode: Literal["candidate", "recruiter"] = "candidate"
    target_role: Optional[str] = None
    experience_level: str = "Mid-Level"
    onboarding_completed: bool = True


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_length(cls, value: str) -> str:
        return _validate_password_strength(value)


@router.post("/register", response_model=UserResponse)
@limiter.limit("5/minute")
def register(request: Request, user_in: UserCreate, session: Session = Depends(get_session)):
    normalized_email = user_in.email.strip().lower()
    user = session.exec(select(User).where(User.email == normalized_email)).first()
    if user:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = get_password_hash(user_in.password)
    db_user = User(
        email=normalized_email,
        hashed_password=hashed_password,
        full_name=user_in.full_name.strip() if user_in.full_name else None,
    )
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    normalized_email = form_data.username.strip().lower()
    user = session.exec(select(User).where(User.email == normalized_email)).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token missing")

    try:
        payload = security_manager.decode_token(refresh_token, expected_type="refresh")
        user_id: Optional[str] = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        new_access_token = create_access_token(subject=user_id)
        return {"access_token": new_access_token, "token_type": "bearer"}
    except (JWTError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("refresh_token", path="/", samesite="lax")
    return {"detail": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/onboarding", response_model=UserResponse)
def update_onboarding(
    payload: OnboardingUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    current_user.full_name = payload.full_name.strip() if payload.full_name else None
    current_user.role_mode = payload.role_mode
    current_user.target_role = payload.target_role.strip() if payload.target_role else None
    current_user.experience_level = payload.experience_level.strip() or "Mid-Level"
    current_user.onboarding_completed = payload.onboarding_completed
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return current_user


@router.post("/change-password")
def change_password(
    request_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if not verify_password(request_data.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect old password")

    current_user.hashed_password = get_password_hash(request_data.new_password)
    session.add(current_user)
    session.commit()
    return {"detail": "Password updated successfully"}


@router.delete("/account")
def delete_account(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    session.delete(current_user)
    session.commit()
    return {"detail": "Account deleted successfully"}
