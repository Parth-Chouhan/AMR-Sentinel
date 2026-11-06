"""
tests/backend/test_users.py
===========================
Tests for user profile endpoints and role-based access control.
"""

import pytest
import httpx
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_role
from app.main import app
from app.models.laboratory import Laboratory
from app.models.membership import LaboratoryMembership
from app.models.user import User, UserRole

# Helper test router for testing RBAC dependency factory
rbac_test_router = APIRouter(prefix="/api/v1/test-rbac")


@rbac_test_router.get("/admin-only")
async def admin_only_endpoint(
    current_user: User = Depends(require_role(UserRole.GLOBAL_ADMIN.value)),
):
    return {"message": "Welcome Admin", "user_id": str(current_user.id)}


app.include_router(rbac_test_router)


@pytest.mark.asyncio
async def test_get_me_success(
    client: httpx.AsyncClient,
    test_user: User,
    user_headers: dict,
):
    """Test retrieving current user profile with valid JWT."""
    response = await client.get("/api/v1/users/me", headers=user_headers)
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == str(test_user.id)
    assert data["email"] == test_user.email
    assert data["full_name"] == test_user.full_name
    assert data["role"] == test_user.role
    assert "password" not in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_get_me_with_memberships(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_user: User,
    test_laboratory: Laboratory,
    user_headers: dict,
):
    """Test /me returns assigned laboratory memberships."""
    membership = LaboratoryMembership(
        user_id=test_user.id,
        laboratory_id=test_laboratory.id,
        permission_level="ADMIN",
    )
    db_session.add(membership)
    await db_session.commit()

    response = await client.get("/api/v1/users/me", headers=user_headers)
    assert response.status_code == 200

    data = response.json()
    assert len(data["memberships"]) == 1
    assert data["memberships"][0]["laboratory_id"] == str(test_laboratory.id)
    assert data["memberships"][0]["permission_level"] == "ADMIN"


@pytest.mark.asyncio
async def test_get_me_unauthorized_missing_token(client: httpx.AsyncClient):
    """Test requesting /me without Authorization header returns 401."""
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_invalid_token(client: httpx.AsyncClient):
    """Test requesting /me with invalid token returns 401."""
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_inactive_user(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_user: User,
    user_headers: dict,
):
    """Test active token for a deactivated user account returns 403."""
    test_user.is_active = False
    await db_session.commit()

    response = await client.get("/api/v1/users/me", headers=user_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_rbac_admin_allowed(
    client: httpx.AsyncClient,
    admin_headers: dict,
):
    """Test user with GLOBAL_ADMIN role can access admin-only endpoint."""
    response = await client.get("/api/v1/test-rbac/admin-only", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Welcome Admin"


@pytest.mark.asyncio
async def test_rbac_technician_forbidden(
    client: httpx.AsyncClient,
    user_headers: dict,
):
    """Test user with LAB_TECHNICIAN role is forbidden from admin-only endpoint."""
    response = await client.get("/api/v1/test-rbac/admin-only", headers=user_headers)
    assert response.status_code == 403
    assert "not authorized" in response.json()["detail"]
