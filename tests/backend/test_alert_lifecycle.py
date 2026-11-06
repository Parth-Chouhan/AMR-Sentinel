"""
tests/backend/test_alert_lifecycle.py
=====================================
Tests for SurveillanceAlert lifecycle state machine via the alerts API:
ACKNOWLEDGED, UNDER_INVESTIGATION, RESOLVED, and DISMISSED transitions.

Verifies:
- ACKNOWLEDGED records user ID and timestamp.
- RESOLVED records user ID and timestamp.
- DISMISSED requires explicit dismissal_reason (HTTP 400 if absent).
- DISMISSED with reason succeeds.
- Investigation notes are recorded correctly.
- Alert listing can be filtered by status.
- Cross-organization access is denied (HTTP 404).
"""

import uuid
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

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
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Shared seeding helper
# ---------------------------------------------------------------------------

async def create_test_alert(
    db: AsyncSession,
    laboratory: Laboratory,
    organism: Organism,
    antibiotic: Antibiotic,
    alert_month: str = "2024-04",
    alert_status: str = AlertStatus.NEW.value,
) -> SurveillanceAlert:
    """
    Create a minimal BaselineAssessment → DetectionRun → SurveillanceAlert chain
    and persist it to the test database.
    """
    baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=laboratory.id,
        organism_id=organism.id,
        antibiotic_id=antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        missing_observations_count=0,
        total_tested=600,
        total_resistant=60,
        baseline_probability=0.10,
        ci_lower_95=0.078,
        ci_upper_95=0.126,
        integrity_status=BaselineEligibilityStatus.ACCEPTED.value,
        trend_detected=False,
        changepoint_detected=False,
    )
    db.add(baseline)
    await db.flush()

    run = DetectionRun(
        id=uuid.uuid4(),
        laboratory_id=laboratory.id,
        organism_id=organism.id,
        antibiotic_id=antibiotic.id,
        baseline_assessment_id=baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-06",
        detector_name="BinomialLikelihoodRatioCUSUM",
        delta_parameter=0.10,
        h_threshold_parameter=8.0,
        scored_months_count=6,
        total_alerts_count=1,
        run_status="COMPLETED",
        executed_at=datetime.now(timezone.utc),
    )
    db.add(run)
    await db.flush()

    alert = SurveillanceAlert(
        id=uuid.uuid4(),
        detection_run_id=run.id,
        laboratory_id=laboratory.id,
        organism_id=organism.id,
        antibiotic_id=antibiotic.id,
        alert_month=alert_month,
        month_index=15,
        cusum_score=9.42,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=18,
        observed_proportion=0.36,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=alert_status,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return alert


# ---------------------------------------------------------------------------
# 1. ACKNOWLEDGED records user and timestamp
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_acknowledge_records_user_and_timestamp(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
    admin_headers: dict,
):
    """ACKNOWLEDGED transition must record the approving user ID and timestamp."""
    alert = await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    payload = {"status": "ACKNOWLEDGED"}
    res = await client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json=payload,
        headers=admin_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["alert_status"] == "ACKNOWLEDGED"
    assert data["acknowledged_by_user_id"] == str(test_admin.id)
    assert data["acknowledged_at"] is not None


# ---------------------------------------------------------------------------
# 2. RESOLVED records user and timestamp
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_resolve_records_user_and_timestamp(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    test_admin: User,
    admin_headers: dict,
):
    """RESOLVED transition must record the resolving user ID and timestamp."""
    alert = await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    payload = {"status": "RESOLVED", "investigation_notes": "Signal confirmed spurious after culture review."}
    res = await client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json=payload,
        headers=admin_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["alert_status"] == "RESOLVED"
    assert data["resolved_by_user_id"] == str(test_admin.id)
    assert data["resolved_at"] is not None
    assert "spurious" in data["investigation_notes"]


# ---------------------------------------------------------------------------
# 3. DISMISSED without reason → HTTP 400
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_dismiss_requires_reason(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
):
    """Dismissal without dismissal_reason must be rejected with HTTP 400."""
    alert = await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    payload = {"status": "DISMISSED"}
    res = await client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json=payload,
        headers=admin_headers,
    )
    assert res.status_code == 400
    assert "dismissal" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 4. DISMISSED with reason succeeds
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_dismiss_with_reason_succeeds(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
):
    """Dismissal with a non-empty dismissal_reason must succeed."""
    alert = await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    payload = {
        "status": "DISMISSED",
        "dismissal_reason": "Confirmed equipment calibration error — not a true resistance shift.",
    }
    res = await client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json=payload,
        headers=admin_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["alert_status"] == "DISMISSED"
    assert "calibration error" in data["dismissal_reason"]


# ---------------------------------------------------------------------------
# 5. Alert listing filtered by status
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_list_filtered_by_status(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
):
    """List endpoint must correctly filter alerts by alert_status."""
    # Create two NEW alerts and one DISMISSED
    await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic,
        alert_month="2024-01", alert_status=AlertStatus.NEW.value,
    )
    await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic,
        alert_month="2024-02", alert_status=AlertStatus.NEW.value,
    )
    await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic,
        alert_month="2024-03", alert_status=AlertStatus.DISMISSED.value,
    )

    # Filter: only NEW
    res_new = await client.get(
        "/api/v1/alerts",
        params={"laboratory_id": str(test_laboratory.id), "alert_status": "NEW"},
        headers=admin_headers,
    )
    assert res_new.status_code == 200
    new_data = res_new.json()
    assert len(new_data) == 2
    assert all(a["alert_status"] == "NEW" for a in new_data)

    # Filter: only DISMISSED
    res_dismissed = await client.get(
        "/api/v1/alerts",
        params={"laboratory_id": str(test_laboratory.id), "alert_status": "DISMISSED"},
        headers=admin_headers,
    )
    assert res_dismissed.status_code == 200
    dismissed_data = res_dismissed.json()
    assert len(dismissed_data) == 1
    assert dismissed_data[0]["alert_status"] == "DISMISSED"


# ---------------------------------------------------------------------------
# 6. Cross-organization access denied
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_cross_organization_access_denied(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    external_laboratory: Laboratory,
    user_headers: dict,
):
    """
    A non-admin user from organization A must receive HTTP 404 when trying to
    access an alert belonging to organization B's laboratory.

    Note: GLOBAL_ADMIN can cross org boundaries by design. This test uses
    user_headers (LAB_TECHNICIAN from test_organization) to verify isolation.
    """
    # Create alert for EXTERNAL lab
    ext_alert = await create_test_alert(
        db_session, external_laboratory, test_organism, test_antibiotic
    )

    # Test user (LAB_TECHNICIAN, org A) tries to read the external alert by ID
    res = await client.get(
        f"/api/v1/alerts/{ext_alert.id}",
        headers=user_headers,
    )
    # Must be denied — 403 or 404 (not 200)
    assert res.status_code in (403, 404)


# ---------------------------------------------------------------------------
# 7. UNDER_INVESTIGATION transition with notes
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_alert_under_investigation_with_notes(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
    admin_headers: dict,
):
    """UNDER_INVESTIGATION transition must accept and persist investigation notes."""
    alert = await create_test_alert(
        db_session, test_laboratory, test_organism, test_antibiotic
    )

    payload = {
        "status": "UNDER_INVESTIGATION",
        "investigation_notes": "Collecting additional isolates for phenotype confirmation.",
    }
    res = await client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json=payload,
        headers=admin_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["alert_status"] == "UNDER_INVESTIGATION"
    assert "phenotype confirmation" in data["investigation_notes"]
