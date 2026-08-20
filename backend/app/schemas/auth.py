"""Authentication schemas."""

from pydantic import EmailStr, Field

from app.schemas.common import APIModel


class LoginRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class TokenResponse(APIModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(APIModel):
    refresh_token: str


class OfficerResponse(APIModel):
    officer_id: str
    email: EmailStr
    role: str
    first_name: str
    last_name: str
    department: dict
    phone: str | None = None
    profile_image_path: str | None = None
    is_active: bool = True
