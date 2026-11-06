"""
tests/backend/test_baseline_assessment.py
=========================================
Tests for BaselineAssessmentService and API endpoints:
Phase I historical screening (ACCEPTED, REVIEW, REJECTED),
Wilson score intervals, and review override authorization.
"""

import uuid
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import MonthlyASTAggregate
from app.models.laboratory import Laboratory
from app.models.reference import Antibiotic, Organism
from app.models.surveillance import BaselineAssessment, BaselineEligibilityStatus
from app.services.baseline_assessment_service import BaselineAssessmentService


async def create_historical_aggregates(
    db: AsyncSession,
    laboratory_id: uuid.UUID,
    organism_id: uuid.UUID,
    antibiotic_id: uuid.UUID,
    pattern: str = "clean_stable",
):
    """Seed 12 historical monthly aggregates for calibration window 2023-01 to 2023-12."""
    for m in range(1, 13):
        ym = f"2023-{m:02d}"
        if pattern == "clean_stable":
            n_tested = 50
            n_resistant = 5  # stable ~10%
        elif pattern == "trend_increase":
            n_tested = 50
            n_resistant = int(round(5 + (m * 2.5)))  # sharp increase from 10% to 70%
        elif pattern == "insufficient_volume":
            n_tested = 5
            n_resistant = 1  # Total 12*5 = 60 tested (< 100 threshold)
        elif pattern == "severe_missingness":
            if m > 3:  # only 3 months observed (< 6 threshold)
                continue
            n_tested = 50
            n_resistant = 5
        else:
            n_tested = 50
            n_resistant = 5

        prop = (n_resistant / n_tested) if n_tested > 0 else 0.0
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=laboratory_id,
            organism_id=organism_id,
            antibiotic_id=antibiotic_id,
            year_month=ym,
            month_index=2023 * 12 + m,
            n_tested=n_tested,
            n_resistant=n_resistant,
            n_intermediate=0,
            n_susceptible=n_tested - n_resistant,
            n_not_defined=0,
            n_excluded=0,
            raw_resistance_proportion=round(prop, 5),
            is_sparse_month=n_tested < 10,
            is_missing_month=n_tested == 0,
        )
        db.add(agg)

    await db.commit()


@pytest.mark.asyncio
async def test_baseline_assessment_clean_stable_accepted(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify clean, stable 12-month series is evaluated as ACCEPTED."""
    await create_historical_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        pattern="clean_stable",
    )

    assessment = await BaselineAssessmentService.assess_stream(
        db=db_session,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )

    assert assessment.integrity_status == BaselineEligibilityStatus.ACCEPTED.value
    assert assessment.valid_observations_count == 12
    assert assessment.total_tested == 600
    assert assessment.total_resistant == 60
    assert assessment.baseline_probability == 0.10
    assert assessment.ci_lower_95 is not None
    assert assessment.ci_upper_95 is not None
    assert assessment.trend_detected is False
    assert assessment.changepoint_detected is False


@pytest.mark.asyncio
async def test_baseline_assessment_trend_flagged_review(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify strong upward trend during calibration window is marked as REVIEW."""
    await create_historical_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        pattern="trend_increase",
    )

    assessment = await BaselineAssessmentService.assess_stream(
        db=db_session,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )

    assert assessment.integrity_status == BaselineEligibilityStatus.REVIEW.value
    assert assessment.is_override_approved is False


@pytest.mark.asyncio
async def test_baseline_assessment_insufficient_volume_review(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """
    Verify pooled volume < 100 tested isolates (12 months × 5/month = 60 total)
    results in REVIEW status (REASON_REVIEW_LOW_SAMPLE_VOLUME).

    The engine's classification logic:
    - Volumes below min_total_tested (100) → REVIEW_ prefix reason → REVIEW status.
    - REJECTED status requires structural failure (< 6 valid months OR < 75% coverage
      OR zero tested), which 12 fully-observed months do NOT trigger.
    """
    await create_historical_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        pattern="insufficient_volume",
    )

    assessment = await BaselineAssessmentService.assess_stream(
        db=db_session,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )

    # 60 total isolates < 100 threshold → REVIEW (low sample volume), not REJECTED
    assert assessment.integrity_status == BaselineEligibilityStatus.REVIEW.value
    assert assessment.total_tested == 60
    assert assessment.total_tested < 100
    assert assessment.valid_observations_count == 12


@pytest.mark.asyncio
async def test_baseline_assessment_severe_missingness_rejected(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """
    Verify severe missingness (3 of 12 months observed) triggers REJECTED.

    The engine's hard-rejection criteria:
    - valid_obs < min_valid_observations (6) → REJECT_INSUFFICIENT_OBS
    - coverage_pct < min_coverage_pct (75%) → REJECT_LOW_COVERAGE
    Both conditions apply when only 3 of 12 months have data.
    """
    await create_historical_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        pattern="severe_missingness",
    )

    assessment = await BaselineAssessmentService.assess_stream(
        db=db_session,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )

    assert assessment.integrity_status == BaselineEligibilityStatus.REJECTED.value
    # Only 3 months observed; 9 are absent (treated as missing by the service)
    assert assessment.valid_observations_count < 6


@pytest.mark.asyncio
async def test_baseline_assessment_api_endpoints(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
):
    """Test POST /api/v1/baselines/assess and GET /api/v1/baselines."""
    await create_historical_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        pattern="clean_stable",
    )

    payload = {
        "laboratory_id": str(test_laboratory.id),
        "organism_id": str(test_organism.id),
        "antibiotic_id": str(test_antibiotic.id),
        "calibration_start_month": "2023-01",
    }
    res = await client.post("/api/v1/baselines/assess", json=payload, headers=admin_headers)
    assert res.status_code == 201

    data = res.json()
    assert data["integrity_status"] == "ACCEPTED"
    assessment_id = data["id"]

    # Query baseline details
    detail_res = await client.get(f"/api/v1/baselines/{assessment_id}", headers=admin_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["calibration_start_month"] == "2023-01"


@pytest.mark.asyncio
async def test_review_override_authorization_and_rejection_safeguards(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
    user_headers: dict,
):
    """
    Verify review override behavior:
    - Administrator can override REVIEW baseline.
    - Technician is forbidden from overriding.
    - Overriding REJECTED baseline is strictly prohibited (400 Bad Request).
    """
    # 1. Create a REVIEW baseline
    await create_historical_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        pattern="trend_increase",
    )
    rev_assessment = await BaselineAssessmentService.assess_stream(
        db=db_session,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )
    assert rev_assessment.integrity_status == "REVIEW"

    # 2. Technician attempt fails with 403
    override_payload = {
        "justification": "Epidemiological committee reviewed trend and confirmed protocol change.",
        "is_research_override": True,
    }
    tech_res = await client.post(
        f"/api/v1/baselines/{rev_assessment.id}/override",
        json=override_payload,
        headers=user_headers,
    )
    assert tech_res.status_code == 403

    # 3. Admin attempt succeeds with 200
    admin_res = await client.post(
        f"/api/v1/baselines/{rev_assessment.id}/override",
        json=override_payload,
        headers=admin_headers,
    )
    assert admin_res.status_code == 200
    assert admin_res.json()["is_override_approved"] is True
    assert admin_res.json()["override_justification"] == override_payload["justification"]

    # 4. Attempting to override REJECTED baseline must fail with 400
    rej_assessment = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=3,
        missing_observations_count=9,
        total_tested=30,
        total_resistant=3,
        integrity_status="REJECTED",
    )
    db_session.add(rej_assessment)
    await db_session.commit()

    rej_res = await client.post(
        f"/api/v1/baselines/{rej_assessment.id}/override",
        json=override_payload,
        headers=admin_headers,
    )
    assert rej_res.status_code == 400
    assert "REJECTED baselines cannot be overridden" in rej_res.json()["detail"]

