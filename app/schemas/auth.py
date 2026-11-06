"""
app/schemas/auth.py
===================
Pydantic schemas for authentication and tokens.
"""

from typing import Optional
from pydantic import BaseModel, EmailStr

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # in seconds
    user: UserResponse


class TokenPayload(BaseModel):
    sub: str  # user id (UUID string)
    org_id: str  # organization id (UUID string)
    role: str
    exp: Optional[int] = None

