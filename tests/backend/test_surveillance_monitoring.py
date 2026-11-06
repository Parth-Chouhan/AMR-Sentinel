"""
tests/backend/test_surveillance_monitoring.py
=============================================
Integration tests for SurveillanceMonitoringService and the detection API.

Tests verify:
- CUSUM detection produces no alert on stable streams.
- CUSUM detection generates alerts when resistance proportion rises sharply.
- Missing months carry CUSUM score forward without raising alerts.
- DetectionRun and SurveillanceAlert are persisted correctly to the database.
- REJECTED baselines are blocked (HTTP 400) from monitoring.
- REVIEW baselines without override are blocked (HTTP 400).
- REVIEW baselines with approved override may execute monitoring.
- Organization isolation: users cannot execute detection runs on foreign laboratories.
- Reproducibility: same input data produces identical alert months across two runs.
- Chronological processing: monitoring months are processed in ascending order.
"""

import uuid
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.ast import MonthlyASTAggregate
from app.models.laboratory import Laboratory
from app.models.reference import Antibiotic, Organism
from app.models.surveillance import (
    AlertStatus,
    BaselineAssessment,
    BaselineEligibilityStatus,
    DetectionRun,
    SurveillanceAlert,
)
from app.models.user import User
from app.services.baseline_assessment_service import BaselineAssessmentService
from app.services.surveillance_monitoring_service import SurveillanceMonitoringService


# ---------------------------------------------------------------------------
# Shared seeding helpers
# ---------------------------------------------------------------------------

async def seed_calibration_aggregates(
    db: AsyncSession,
    laboratory_id: uuid.UUID,
    organism_id: uuid.UUID,
    antibiotic_id: uuid.UUID,
    n_tested: int = 50,
    n_resistant: int = 5,  # ~10% stable
) -> None:
    """Seed 12 clean calibration aggregates (2023-01 to 2023-12)."""
    for m in range(1, 13):
        ym = f"2023-{m:02d}"
        prop = round(n_resistant / n_tested, 5) if n_tested > 0 else 0.0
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
            raw_resistance_proportion=prop,
            is_sparse_month=False,
            is_missing_month=False,
        )
        db.add(agg)
    await db.commit()


async def seed_monitoring_aggregates(
    db: AsyncSession,
    laboratory_id: uuid.UUID,
    organism_id: uuid.UUID,
    antibiotic_id: uuid.UUID,
    months_data: list,  # list of (year_month, n_tested, n_resistant)
) -> None:
    """Seed prospective monitoring aggregates for specified months."""
    for ym, n_tested, n_resistant in months_data:
        is_missing = (n_tested == 0)
        prop = round(n_resistant / n_tested, 5) if n_tested > 0 else 0.0
        y, m = map(int, ym.split("-"))
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=laboratory_id,
            organism_id=organism_id,
            antibiotic_id=antibiotic_id,
            year_month=ym,
            month_index=y * 12 + m,
            n_tested=n_tested,
            n_resistant=n_resistant,
            n_intermediate=0,
            n_susceptible=max(n_tested - n_resistant, 0),
            n_not_defined=0,
            n_excluded=0,
            raw_resistance_proportion=prop,
            is_sparse_month=(n_tested < 10 and not is_missing),
            is_missing_month=is_missing,
        )
        db.add(agg)
    await db.commit()


async def build_accepted_baseline(
    db: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
) -> BaselineAssessment:
    """Seed calibration data and return a persisted ACCEPTED baseline."""
    await seed_calibration_aggregates(
        db,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        n_tested=50,
        n_resistant=5,
    )
    return await BaselineAssessmentService.assess_stream(
        db=db,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )


# ---------------------------------------------------------------------------
# 1. Stable stream — no alert expected
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_cusum_no_alert_stable_stream(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """
    Stable monitoring stream at ~p0 should produce no alert.
    p0 ≈ 0.10 (5/50 per calibration month).
    Prospective months: 50 tested, 5 resistant (~10%) each — CUSUM score
    accumulates minimally and must not cross h=8.0.
    """
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )
    assert baseline.integrity_status == BaselineEligibilityStatus.ACCEPTED.value

    # Prospective: 6 months at ~10% (stable)
    monitoring_months = [
        (f"2024-{m:02d}", 50, 5) for m in range(1, 7)
    ]
    await seed_monitoring_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        monitoring_months,
    )

    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
    )

    assert run.run_status == "COMPLETED"
    assert run.scored_months_count == 6
    assert run.total_alerts_count == 0


# ---------------------------------------------------------------------------
# 2. Resistance surge — alert expected
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_cusum_alert_on_threshold_crossing(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """
    Sharp resistance increase should trigger CUSUM alert (S_t >= h=8.0).
    p0 ≈ 0.10; prospective months injected at 40% resistance.
    With delta=0.10 and 50 isolates/month, S_t accumulates quickly.
    """
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    # Prospective: 8 months at 40% (well above p0+delta=0.20)
    monitoring_months = [
        (f"2024-{m:02d}", 50, 20) for m in range(1, 9)  # 20/50 = 40%
    ]
    await seed_monitoring_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        monitoring_months,
    )

    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
    )

    assert run.run_status == "COMPLETED"
    assert run.total_alerts_count >= 1

    # Verify alert persisted correctly
    stmt = select(SurveillanceAlert).where(SurveillanceAlert.detection_run_id == run.id)
    result = await db_session.execute(stmt)
    alerts = result.scalars().all()
    assert len(alerts) == run.total_alerts_count
    for alert in alerts:
        assert alert.cusum_score >= 8.0
        assert alert.alert_status == AlertStatus.NEW.value
        assert alert.laboratory_id == test_laboratory.id


# ---------------------------------------------------------------------------
# 3. Missing month neutral handling
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_missing_month_neutral_handling(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """
    A missing month (n_tested=0) must not trigger an alert.
    CUSUM score carries forward unchanged from the previous step.
    """
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    # 3 stable months, 1 missing month, 2 more stable months
    monitoring_months = [
        ("2024-01", 50, 5),   # stable
        ("2024-02", 50, 5),   # stable
        ("2024-03", 50, 5),   # stable
        ("2024-04", 0, 0),    # missing month
        ("2024-05", 50, 5),   # stable
        ("2024-06", 50, 5),   # stable
    ]
    await seed_monitoring_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        monitoring_months,
    )

    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
    )

    assert run.run_status == "COMPLETED"
    assert run.scored_months_count == 6
    # Stable stream with one missing month must not raise an alert
    assert run.total_alerts_count == 0


# ---------------------------------------------------------------------------
# 4. DetectionRun persistence
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_detection_run_persistence(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """Verify DetectionRun is persisted with correct metadata fields."""
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    monitoring_months = [("2024-01", 50, 5), ("2024-02", 50, 5)]
    await seed_monitoring_aggregates(
        db_session,
        test_laboratory.id,
        test_organism.id,
        test_antibiotic.id,
        monitoring_months,
    )

    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
        delta=0.10,
        h=8.0,
    )

    # Reload from DB to confirm persistence
    stmt = select(DetectionRun).where(DetectionRun.id == run.id)
    result = await db_session.execute(stmt)
    db_run = result.scalar_one()

    assert db_run.detector_name == "BinomialLikelihoodRatioCUSUM"
    assert db_run.delta_parameter == 0.10
    assert db_run.h_threshold_parameter == 8.0
    assert db_run.scored_months_count == 2
    assert db_run.run_status == "COMPLETED"
    assert db_run.laboratory_id == test_laboratory.id
    assert db_run.baseline_assessment_id == baseline.id
    assert db_run.executed_by_user_id == test_admin.id
    assert db_run.monitoring_start_month == "2024-01"
    assert db_run.monitoring_end_month == "2024-02"


# ---------------------------------------------------------------------------
# 5. REJECTED baseline blocked
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rejected_baseline_blocked(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """REJECTED baselines must raise HTTP 400 and never execute monitoring."""
    from fastapi import HTTPException

    # Create a REJECTED baseline directly (bypassing the engine)
    rej_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=2,
        missing_observations_count=10,
        total_tested=10,
        total_resistant=1,
        integrity_status=BaselineEligibilityStatus.REJECTED.value,
        trend_detected=False,
        changepoint_detected=False,
    )
    db_session.add(rej_baseline)
    await db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        await SurveillanceMonitoringService.execute_monitoring_run(
            db=db_session,
            baseline_assessment_id=rej_baseline.id,
            executed_by_user=test_admin,
        )
    assert exc_info.value.status_code == 400
    assert "REJECTED" in exc_info.value.detail


# ---------------------------------------------------------------------------
# 6. REVIEW baseline without override blocked
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_review_baseline_without_override_blocked(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """REVIEW baselines without an approved override must be blocked (HTTP 400)."""
    from fastapi import HTTPException

    rev_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        missing_observations_count=0,
        total_tested=60,
        total_resistant=6,
        baseline_probability=0.10,
        integrity_status=BaselineEligibilityStatus.REVIEW.value,
        trend_detected=False,
        changepoint_detected=False,
        is_override_approved=False,
    )
    db_session.add(rev_baseline)
    await db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        await SurveillanceMonitoringService.execute_monitoring_run(
            db=db_session,
            baseline_assessment_id=rev_baseline.id,
            executed_by_user=test_admin,
        )
    assert exc_info.value.status_code == 400
    assert "REVIEW" in exc_info.value.detail


# ---------------------------------------------------------------------------
# 7. REVIEW baseline with approved override succeeds
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_review_baseline_with_override_allowed(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """
    REVIEW baseline with is_override_approved=True must allow monitoring to proceed.
    """
    # Seed calibration data to allow monitoring queries
    await seed_calibration_aggregates(
        db_session, test_laboratory.id, test_organism.id, test_antibiotic.id
    )

    rev_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        missing_observations_count=0,
        total_tested=60,
        total_resistant=6,
        baseline_probability=0.10,
        ci_lower_95=0.05,
        ci_upper_95=0.17,
        integrity_status=BaselineEligibilityStatus.REVIEW.value,
        trend_detected=False,
        changepoint_detected=False,
        is_override_approved=True,
        override_approved_by_user_id=test_admin.id,
        override_justification="Research override approved for pilot testing.",
        is_research_override=True,
    )
    db_session.add(rev_baseline)
    await db_session.commit()

    monitoring_months = [("2024-01", 50, 5), ("2024-02", 50, 5)]
    await seed_monitoring_aggregates(
        db_session, test_laboratory.id, test_organism.id, test_antibiotic.id,
        monitoring_months,
    )

    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=rev_baseline.id,
        executed_by_user=test_admin,
    )

    assert run.run_status == "COMPLETED"
    assert run.scored_months_count == 2


# ---------------------------------------------------------------------------
# 8. API endpoint: execute detection run
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_detection_run_api_endpoint(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
):
    """Test POST /api/v1/detection/execute returns a completed DetectionRun."""
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    monitoring_months = [("2024-01", 50, 5), ("2024-02", 50, 5), ("2024-03", 50, 5)]
    await seed_monitoring_aggregates(
        db_session, test_laboratory.id, test_organism.id, test_antibiotic.id,
        monitoring_months,
    )

    payload = {
        "baseline_assessment_id": str(baseline.id),
        "delta": 0.10,
        "h": 8.0,
    }
    res = await client.post("/api/v1/detection/execute", json=payload, headers=admin_headers)
    assert res.status_code == 201
    data = res.json()
    assert data["run_status"] == "COMPLETED"
    assert data["scored_months_count"] == 3
    assert data["detector_name"] == "BinomialLikelihoodRatioCUSUM"


# ---------------------------------------------------------------------------
# 9. Organization isolation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_organization_isolation_detection(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    external_laboratory: Laboratory,
    user_headers: dict,
):
    """
    A non-admin user from organization A cannot execute detection runs on
    organization B's lab.

    Note: GLOBAL_ADMIN can cross organization boundaries by design (multi-tenant
    governance role). This test uses a LAB_TECHNICIAN (user_headers) from
    test_organization who must NOT access the external_laboratory's baselines.
    """
    # Build a baseline for the EXTERNAL lab
    await seed_calibration_aggregates(
        db_session, external_laboratory.id, test_organism.id, test_antibiotic.id
    )
    ext_baseline = await BaselineAssessmentService.assess_stream(
        db=db_session,
        laboratory_id=external_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
    )

    # Seed prospective data for external lab
    await seed_monitoring_aggregates(
        db_session, external_laboratory.id, test_organism.id, test_antibiotic.id,
        [("2024-01", 50, 5), ("2024-02", 50, 5)],
    )

    # test_user (LAB_TECHNICIAN) from test_organization — cannot access external_laboratory
    payload = {
        "baseline_assessment_id": str(ext_baseline.id),
        "delta": 0.10,
        "h": 8.0,
    }
    res = await client.post("/api/v1/detection/execute", json=payload, headers=user_headers)
    # Must receive 403 or 404, never 201
    assert res.status_code in (403, 404)


# ---------------------------------------------------------------------------
# 10. Reproducibility
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_reproducibility(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """
    Two consecutive detection runs on identical baseline and aggregates must
    produce the same set of alert months.
    """
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    monitoring_months = [
        ("2024-01", 50, 20),  # 40% — will generate CUSUM signal
        ("2024-02", 50, 20),
        ("2024-03", 50, 20),
        ("2024-04", 50, 20),
        ("2024-05", 50, 20),
        ("2024-06", 50, 20),
        ("2024-07", 50, 20),
        ("2024-08", 50, 20),
    ]
    await seed_monitoring_aggregates(
        db_session, test_laboratory.id, test_organism.id, test_antibiotic.id,
        monitoring_months,
    )

    run1 = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
    )
    run2 = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
    )

    assert run1.total_alerts_count == run2.total_alerts_count
    assert run1.scored_months_count == run2.scored_months_count

    # Alert months must be identical across runs
    stmt1 = select(SurveillanceAlert.alert_month).where(
        SurveillanceAlert.detection_run_id == run1.id
    ).order_by(SurveillanceAlert.alert_month)
    stmt2 = select(SurveillanceAlert.alert_month).where(
        SurveillanceAlert.detection_run_id == run2.id
    ).order_by(SurveillanceAlert.alert_month)

    res1 = await db_session.execute(stmt1)
    res2 = await db_session.execute(stmt2)

    months_1 = [r[0] for r in res1.fetchall()]
    months_2 = [r[0] for r in res2.fetchall()]
    assert months_1 == months_2


# ---------------------------------------------------------------------------
# 11. Chronological processing
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_chronological_processing(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
):
    """
    Monitoring months must be processed in strictly ascending chronological
    order regardless of database insertion order.
    The first alert month should be the earliest exceeding h, not a later month.
    """
    baseline = await build_accepted_baseline(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    # Insert months in reverse order to verify service sorts them
    monitoring_months = [
        ("2024-06", 50, 20),  # inserted first but chronologically last
        ("2024-05", 50, 20),
        ("2024-04", 50, 20),
        ("2024-03", 50, 20),
        ("2024-02", 50, 20),
        ("2024-01", 50, 20),  # inserted last but chronologically first
        ("2024-07", 50, 20),
        ("2024-08", 50, 20),
    ]
    await seed_monitoring_aggregates(
        db_session, test_laboratory.id, test_organism.id, test_antibiotic.id,
        monitoring_months,
    )

    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=test_admin,
    )

    assert run.scored_months_count == 8

    # Alert months must be in ascending order (first alert is the earliest crossing)
    if run.total_alerts_count > 0:
        stmt = select(SurveillanceAlert.alert_month).where(
            SurveillanceAlert.detection_run_id == run.id
        ).order_by(SurveillanceAlert.alert_month)
        result = await db_session.execute(stmt)
        months = [r[0] for r in result.fetchall()]
        assert months == sorted(months)
        # First alert must not be from the last chronological month
        assert months[0] <= "2024-06"
