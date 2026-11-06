"""
tests/backend/test_auth.py
==========================
Unit and integration tests for authentication: password hashing,
JWT token creation/validation, and login endpoint.
"""

from datetime import timedelta
import pytest
import jwt
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User


def test_password_hashing():
    """Verify bcrypt password hashing and verification."""
    password = "SuperSecurePassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False
    assert verify_password("", hashed) is False


def test_jwt_token_creation_and_decoding():
    """Verify JWT creation and claims roundtrip."""
    claims = {"role": "GLOBAL_ADMIN", "org_id": "test-org-123"}
    token = create_access_token("user-id-456", claims=claims)

    decoded = decode_access_token(token)
    assert decoded["sub"] == "user-id-456"
    assert decoded["role"] == "GLOBAL_ADMIN"
    assert decoded["org_id"] == "test-org-123"
    assert "exp" in decoded


def test_jwt_token_expiration():
    """Verify expired JWT tokens raise ExpiredSignatureError."""
    token = create_access_token(
        "user-id-expired",
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_jwt_invalid_signature():
    """Verify tampered or invalid signature raises PyJWTError."""
    token = create_access_token("valid-user")
    tampered = token[:-5] + "ABCDE"
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(tampered)


@pytest.mark.asyncio
async def test_login_success(client: httpx.AsyncClient, test_user: User):
    """Test login with valid credentials returns JWT token and user profile without password."""
    payload = {
        "email": test_user.email,
        "password": "password123",
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    user_info = data["user"]
    assert user_info["email"] == test_user.email
    assert user_info["full_name"] == test_user.full_name
    assert user_info["role"] == test_user.role
    # Strict requirement: password hashes must NEVER be exposed
    assert "password" not in user_info
    assert "hashed_password" not in user_info


@pytest.mark.asyncio
async def test_login_invalid_password(client: httpx.AsyncClient, test_user: User):
    """Test login with incorrect password returns 401."""
    payload = {
        "email": test_user.email,
        "password": "wrongpassword",
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "access_token" not in response.json()


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: httpx.AsyncClient):
    """Test login with unknown email returns 401."""
    payload = {
        "email": "ghost@nowhere.com",
        "password": "somepassword",
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_inactive_user(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_user: User,
):
    """Test deactivated user cannot log in."""
    test_user.is_active = False
    await db_session.commit()

    payload = {
        "email": test_user.email,
        "password": "password123",
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
