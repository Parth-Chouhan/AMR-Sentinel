"""
tests/backend/test_laboratories.py
==================================
Tests for laboratory management endpoints, multi-tenant isolation,
and permission enforcement.
"""

import uuid
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.laboratory import FacilityType, Laboratory
from app.models.membership import LaboratoryMembership, LaboratoryPermission
from app.models.user import User


@pytest.mark.asyncio
async def test_list_laboratories_filtered_by_organization(
    client: httpx.AsyncClient,
    test_laboratory: Laboratory,
    external_laboratory: Laboratory,
    user_headers: dict,
):
    """Verify listing laboratories only returns facilities within the user's organization."""
    response = await client.get("/api/v1/laboratories", headers=user_headers)
    assert response.status_code == 200

    data = response.json()
    lab_ids = [lab["id"] for lab in data]
    assert str(test_laboratory.id) in lab_ids
    # External organization lab must NOT appear in user's list
    assert str(external_laboratory.id) not in lab_ids


@pytest.mark.asyncio
async def test_create_laboratory_admin_allowed(
    client: httpx.AsyncClient,
    admin_headers: dict,
):
    """Verify administrator can register a new laboratory."""
    payload = {
        "lab_code": "LAB_ICU_WEST",
        "name": "West Wing ICU Diagnostic Unit",
        "facility_type": "HOSPITAL_CLINICAL",
        "country": "USA",
        "city": "Metro City",
    }
    response = await client.post("/api/v1/laboratories", json=payload, headers=admin_headers)
    assert response.status_code == 201

    data = response.json()
    assert data["lab_code"] == "LAB_ICU_WEST"
    assert data["name"] == "West Wing ICU Diagnostic Unit"


@pytest.mark.asyncio
async def test_create_laboratory_technician_forbidden(
    client: httpx.AsyncClient,
    user_headers: dict,
):
    """Verify standard technician cannot create laboratories."""
    payload = {
        "lab_code": "LAB_FORBIDDEN",
        "name": "Unauthorized Lab",
        "facility_type": "HOSPITAL_CLINICAL",
        "country": "USA",
    }
    response = await client.post("/api/v1/laboratories", json=payload, headers=user_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_laboratory_cross_organization_isolation(
    client: httpx.AsyncClient,
    external_laboratory: Laboratory,
    user_headers: dict,
):
    """Verify requesting a laboratory from another organization returns 404 (isolation)."""
    response = await client.get(
        f"/api/v1/laboratories/{external_laboratory.id}",
        headers=user_headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_laboratory_success(
    client: httpx.AsyncClient,
    test_laboratory: Laboratory,
    admin_headers: dict,
):
    """Verify updating laboratory metadata."""
    payload = {"name": "Alpha Reference Laboratory Updated", "city": "Metropolis"}
    response = await client.patch(
        f"/api/v1/laboratories/{test_laboratory.id}",
        json=payload,
        headers=admin_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Alpha Reference Laboratory Updated"
    assert data["city"] == "Metropolis"
