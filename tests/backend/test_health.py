"""
tests/backend/test_health.py
============================
Tests for the /api/v1/health endpoint.
"""

import pytest
import httpx
from unittest.mock import AsyncMock, patch

from app.config import settings


@pytest.mark.asyncio
async def test_health_check_success(client: httpx.AsyncClient):
    """Test health check returns 200 OK and connected status when database is reachable."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert data["version"] == settings.PROJECT_VERSION


@pytest.mark.asyncio
async def test_health_check_failure_no_leak(client: httpx.AsyncClient):
    """Test health check returns 503 and disconnected status without leaking credentials when DB fails."""
    with patch("sqlalchemy.ext.asyncio.AsyncSession.execute", side_effect=Exception("Database connection timeout: postgresql://secret_user:super_secret_pw@db:5432/db")):
        response = await client.get("/api/v1/health")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["database"] == "disconnected"
        assert "secret_user" not in str(data)
        assert "super_secret_pw" not in str(data)


@pytest.mark.asyncio
async def test_root_endpoint(client: httpx.AsyncClient):
    """Test root endpoint returns service metadata."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == settings.APP_NAME
    assert data["version"] == settings.PROJECT_VERSION
    assert "health" in data
