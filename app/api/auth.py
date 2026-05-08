from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr, Field

from app.core.config import settings
from app.core.auth import (
    create_access_token,
    hash_password,
    verify_access_token,
    verify_password,
)
from app.core.storage import JsonlStore

router = APIRouter(prefix="/auth", tags=["auth"])
users_store = JsonlStore("users")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str | None = Field(default=None, max_length=50)
    role: Literal["creator", "provider", "editor"] | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class GoogleLogin(BaseModel):
    id_token: str = Field(min_length=1)


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: str
    created_at: str
    gender: str | None = None
    contact: str | None = None
    birth_date: str | None = None
    preferred_content_types: list[str] = []
    role: str | None = None
    region: str | None = None
    category_tags: list[str] = []
    personality_tags: list[str] = []
    content_style_tags: list[str] = []
    target_audience_ages: list[str] = []
    target_audience_gender: str | None = None
    platform: str | None = None


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    gender: Literal["남성", "여성", "비공개"] | None = None
    contact: str | None = Field(default=None, max_length=50)
    birth_date: str | None = Field(default=None, max_length=20)
    preferred_content_types: list[str] | None = None
    region: str | None = Field(default=None, max_length=30)
    category_tags: list[str] | None = None
    personality_tags: list[str] | None = None
    content_style_tags: list[str] | None = None
    target_audience_ages: list[str] | None = None
    target_audience_gender: Literal["남성 위주", "여성 위주", "혼성"] | None = None
    follower_count: int | None = None
    avg_views: int | None = None
    past_culture_content_count: int | None = None
    completion_rate: float | None = None
    platform: Literal["youtube_shorts", "tiktok", "instagram_reels"] | None = None
    role: Literal["creator", "provider", "editor"] | None = None


class TokenResponse(BaseModel):
    access_token: str


def _public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user.get("name", ""),
        "created_at": user["created_at"],
        "gender": user.get("gender"),
        "contact": user.get("contact"),
        "birth_date": user.get("birth_date"),
        "preferred_content_types": user.get("preferred_content_types", []),
        "role": user.get("role"),
        "region": user.get("region"),
        "category_tags": user.get("category_tags", []),
        "personality_tags": user.get("personality_tags", []),
        "content_style_tags": user.get("content_style_tags", []),
        "target_audience_ages": user.get("target_audience_ages", []),
        "target_audience_gender": user.get("target_audience_gender"),
        "platform": user.get("platform"),
    }


def _find_user_by_email(email: str) -> dict | None:
    normalized_email = email.lower()
    for user in users_store.read_all():
        if user.get("email") == normalized_email:
            return user
    return None


def _normalize_role(role: str | None) -> str | None:
    if role == "editor":
        return "provider"
    return role


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    user_id = verify_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    for user in users_store.read_all():
        if user.get("id") == user_id:
            return user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="User not found",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post("/register", status_code=201)
def register(payload: UserCreate):
    email = payload.email.lower()
    if _find_user_by_email(email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    name = (payload.name or "").strip() or email.split("@")[0]
    user_data: dict = {
        "email": email,
        "name": name,
        "hashed_password": hash_password(payload.password),
    }
    if payload.role:
        user_data["role"] = _normalize_role(payload.role)
    users_store.append(user_data)
    return Response(status_code=201)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin):
    user = _find_user_by_email(payload.email)
    if (
        user is None
        or user.get("hashed_password") is None
        or not verify_password(payload.password, user["hashed_password"])
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user["id"])
    return {"access_token": access_token}


@router.post("/google", response_model=TokenResponse)
@router.post("/google-login", response_model=TokenResponse)
def google_login(payload: GoogleLogin):
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GOOGLE_CLIENT_ID is not configured",
        )

    try:
        from google.auth.transport import requests
        from google.oauth2 import id_token

        google_user = id_token.verify_oauth2_token(
            payload.id_token,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )
    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="google-auth is not installed. Run uv lock and uv sync.",
        ) from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        ) from None

    email = google_user.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token payload",
        )
    email = email.lower()

    user = _find_user_by_email(email)
    if user is None:
        raise HTTPException(status_code=404, detail="가입되지 않은 사용자입니다")

    access_token = create_access_token(subject=user["id"])
    return {"access_token": access_token}


@router.get("/me", response_model=UserPublic)
def me(current_user: dict = Depends(get_current_user)):
    return _public_user(current_user)


@router.patch("/profile", response_model=UserPublic)
def update_profile(
    payload: ProfileUpdate,
    current_user: dict = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_unset=True)
    if "role" in updates:
        updates["role"] = _normalize_role(updates["role"])
    updated = users_store.update(current_user["id"], updates)
    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return _public_user(updated)
