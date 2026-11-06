"""
tests/backend/test_references.py
================================
Tests for reference endpoints: organisms, antibiotics, methods, and standards.
"""

import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reference import Antibiotic, Organism, TestingMethod, TestingStandard


@pytest.mark.asyncio
async def test_get_references_endpoints(
    client: httpx.AsyncClient,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    user_headers: dict,
    db_session: AsyncSession,
):
    """Verify reference listing endpoints return dictionary records."""
    # Add method and standard
    method = TestingMethod(
        method_type="AUTOMATED_INSTRUMENT",
        platform_name="Vitek 2",
        manufacturer="bioMérieux",
    )
    standard = TestingStandard(
        standard_organization="EUCAST",
        edition_version="v13.0 (2023)",
        publication_year=2023,
    )
    db_session.add_all([method, standard])
    await db_session.commit()

    # Organisms
    org_res = await client.get("/api/v1/references/organisms", headers=user_headers)
    assert org_res.status_code == 200
    assert any(o["scientific_name"] == test_organism.scientific_name for o in org_res.json())

    # Antibiotics
    abx_res = await client.get("/api/v1/references/antibiotics", headers=user_headers)
    assert abx_res.status_code == 200
    assert any(a["code"] == test_antibiotic.code for a in abx_res.json())

    # Methods
    method_res = await client.get("/api/v1/references/testing-methods", headers=user_headers)
    assert method_res.status_code == 200
    assert any(m["platform_name"] == "Vitek 2" for m in method_res.json())

    # Standards
    std_res = await client.get("/api/v1/references/testing-standards", headers=user_headers)
    assert std_res.status_code == 200
    assert any(s["standard_organization"] == "EUCAST" for s in std_res.json())
