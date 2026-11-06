"""
tests/backend/test_monthly_aggregation.py
=========================================
Tests for monthly surveillance aggregation service and endpoints:
denominator safeguards, date precision handling, duplicate exclusion,
and aggregate calculations.
"""

from datetime import date
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import ASTObservation, DatePrecision, RawPhenotype
from app.models.laboratory import Laboratory
from app.models.reference import Antibiotic, Organism
from app.services.monthly_aggregation_service import MonthlyAggregationService


@pytest.mark.asyncio
async def test_monthly_aggregation_safeguards(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """
    Verify epidemiological aggregation rules:
    - n_tested excludes uninterpretable (NOT_DEFINED) isolates.
    - Year-only collection dates are not silently assigned to a month.
    - Duplicate isolates are excluded.
    - Sparse flag (< 10 tested) is set.
    """
    # 1. Five Susceptible isolates in 2024-05
    for i in range(5):
        obs = ASTObservation(
            laboratory_id=test_laboratory.id,
            organism_id=test_organism.id,
            antibiotic_id=test_antibiotic.id,
            collection_date=date(2024, 5, 10 + i),
            collection_date_precision=DatePrecision.DAY.value,
            raw_phenotype=RawPhenotype.SUSCEPTIBLE.value,
            is_interpretable=True,
            is_resistant=False,
        )
        db_session.add(obs)

    # 2. Three Resistant isolates in 2024-05
    for i in range(3):
        obs = ASTObservation(
            laboratory_id=test_laboratory.id,
            organism_id=test_organism.id,
            antibiotic_id=test_antibiotic.id,
            collection_date=date(2024, 5, 20 + i),
            collection_date_precision=DatePrecision.DAY.value,
            raw_phenotype=RawPhenotype.RESISTANT.value,
            is_interpretable=True,
            is_resistant=True,
        )
        db_session.add(obs)

    # 3. Two Uninterpretable (NOT_DEFINED) isolates in 2024-05
    for i in range(2):
        obs = ASTObservation(
            laboratory_id=test_laboratory.id,
            organism_id=test_organism.id,
            antibiotic_id=test_antibiotic.id,
            collection_date=date(2024, 5, 25 + i),
            collection_date_precision=DatePrecision.DAY.value,
            raw_phenotype=RawPhenotype.NOT_DEFINED.value,
            is_interpretable=False,
            is_resistant=False,
        )
        db_session.add(obs)

    # 4. One Epidemiological Duplicate in 2024-05 (should be excluded)
    dup = ASTObservation(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        collection_date=date(2024, 5, 28),
        collection_date_precision=DatePrecision.DAY.value,
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
        is_epidemiological_duplicate=True,
    )
    db_session.add(dup)

    # 5. One Year-only observation (YEAR precision) — MUST NOT be assigned to 2024-05 or any month
    year_only = ASTObservation(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        collection_date=date(2024, 1, 1),
        collection_date_precision=DatePrecision.YEAR.value,
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    db_session.add(year_only)

    await db_session.commit()

    # Run aggregation
    aggregates = await MonthlyAggregationService.aggregate_observations(
        db=db_session,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
    )

    assert len(aggregates) == 1
    agg = aggregates[0]
    assert agg.year_month == "2024-05"

    # n_tested MUST be 5 (susceptible) + 3 (resistant) = 8 isolates
    # NOT_DEFINED isolates (2) and duplicate (1) must NOT be included in n_tested
    assert agg.n_tested == 8
    assert agg.n_resistant == 3
    assert agg.n_susceptible == 5
    assert agg.n_not_defined == 2
    assert agg.n_excluded == 1  # 1 duplicate excluded
    assert agg.raw_resistance_proportion == round(3 / 8, 5)
    assert agg.is_sparse_month is True  # n_tested < 10


@pytest.mark.asyncio
async def test_monthly_aggregation_api_endpoints(
    client: httpx.AsyncClient,
    test_laboratory: Laboratory,
    admin_headers: dict,
):
    """Test POST /api/v1/ast/aggregates/compute and GET /api/v1/ast/aggregates."""
    # First upload batch with 12 isolates (non-sparse month >= 10)
    observations = [
        {
            "isolate_id": f"ISO-AGG-{i}",
            "organism": "Klebsiella pneumoniae",
            "antibiotic": "Meropenem",
            "collection_date": "2024-06-10",
            "mic_value_mg_l": 0.5 if i < 10 else 16.0,
            "raw_phenotype": "SUSCEPTIBLE" if i < 10 else "RESISTANT",
        }
        for i in range(12)
    ]
    batch_payload = {
        "laboratory_id": str(test_laboratory.id),
        "observations": observations,
    }
    await client.post(
        "/api/v1/ast/observations/batch",
        json=batch_payload,
        headers=admin_headers,
    )

    # Compute aggregates
    compute_payload = {
        "laboratory_id": str(test_laboratory.id),
        "start_year_month": "2024-01",
        "end_year_month": "2024-12",
    }
    comp_res = await client.post(
        "/api/v1/ast/aggregates/compute",
        json=compute_payload,
        headers=admin_headers,
    )
    assert comp_res.status_code == 200
    aggregates = comp_res.json()
    assert len(aggregates) >= 1

    june_agg = next((a for a in aggregates if a["year_month"] == "2024-06"), None)
    assert june_agg is not None
    assert june_agg["n_tested"] == 12
    assert june_agg["n_resistant"] == 2
    assert june_agg["n_susceptible"] == 10
    assert june_agg["is_sparse_month"] is False

    # Query aggregates
    query_res = await client.get(
        f"/api/v1/ast/aggregates?laboratory_id={test_laboratory.id}&year_month=2024-06",
        headers=admin_headers,
    )
    assert query_res.status_code == 200
    queried = query_res.json()
    assert len(queried) == 1
    assert queried[0]["year_month"] == "2024-06"
