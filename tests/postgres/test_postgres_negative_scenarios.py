"""
tests/postgres/test_postgres_negative_scenarios.py
==================================================
Negative integration test suite verifying robust error handling, authorization
safeguards, and constraint enforcement against live PostgreSQL 18.

Verifies:
- Invalid CSV upload (empty/malformed -> HTTP 400).
- Missing required fields in payloads (HTTP 422).
- Unauthorized laboratory access (unassigned user -> HTTP 403).
- Cross-organization isolation (multi-tenant boundary -> HTTP 404).
- Unauthorized baseline review override (technician role -> HTTP 403).
- Detection execution against a REJECTED baseline (HTTP 400).
- Detection execution against an unapproved REVIEW baseline (HTTP 400).
- Invalid alert lifecycle transitions (DISMISSED without reason -> HTTP 400).
- Non-existent resource identifiers (HTTP 404).
"""

from datetime import datetime, timezone
import uuid
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.laboratory import Laboratory
from app.models.membership import LaboratoryMembership, LaboratoryPermission
from app.models.organization import Organization
from app.models.reference import Antibiotic, Organism
from app.models.surveillance import (
    AlertStatus,
    BaselineAssessment,
    BaselineEligibilityStatus,
    DetectionRun,
    SurveillanceAlert,
)
from app.models.user import User, UserRole

pytestmark = pytest.mark.postgres


# ---------------------------------------------------------------------------
# 1. Invalid CSV Upload
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_invalid_csv_upload_returns_400(
    pg_client: httpx.AsyncClient,
    pg_laboratory: Laboratory,
    pg_admin_headers: dict,
):
    """Uploading malformed or unparseable CSV content must return HTTP 400 Bad Request."""
    malformed_csv = "this,is,not,valid\n" * 5

    res = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("corrupt.csv", malformed_csv.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=pg_admin_headers,
    )
    # The parser rejects missing required column headers
    assert res.status_code == 400
    assert "missing required column headers" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 2. Missing Required Fields in Request Payloads
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_missing_required_payload_fields_returns_422(
    pg_client: httpx.AsyncClient,
    pg_admin_headers: dict,
):
    """Submitting empty or incomplete JSON payloads must trigger Pydantic HTTP 422 Unprocessable Entity."""
    # POST /api/v1/baselines/assess missing all required UUIDs
    res = await pg_client.post(
        "/api/v1/baselines/assess",
        json={},
        headers=pg_admin_headers,
    )
    assert res.status_code == 422

    # POST /api/v1/detection/execute missing baseline_assessment_id
    det_res = await pg_client.post(
        "/api/v1/detection/execute",
        json={"delta": 0.10},
        headers=pg_admin_headers,
    )
    assert det_res.status_code == 422


# ---------------------------------------------------------------------------
# 3. Unauthorized Laboratory Access (Unassigned Technician)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_unassigned_technician_forbidden_from_laboratory(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_organization: Organization,
    pg_laboratory: Laboratory,
):
    """A technician without explicit membership to a laboratory must receive HTTP 403 Forbidden."""
    unassigned_user = User(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        email=f"unassigned_{uuid.uuid4().hex[:6]}@sentinel.org",
        hashed_password="dummy_password",
        full_name="Unassigned Tech",
        role=UserRole.LAB_TECHNICIAN.value,
        is_active=True,
    )
    pg_session.add(unassigned_user)
    await pg_session.flush()

    from app.core.security import create_access_token
    token = create_access_token(
        subject=str(unassigned_user.id),
        claims={"org_id": str(pg_organization.id), "role": unassigned_user.role},
    )
    tech_headers = {"Authorization": f"Bearer {token}"}

    # Attempt to read laboratory details
    res = await pg_client.get(f"/api/v1/laboratories/{pg_laboratory.id}", headers=tech_headers)
    assert res.status_code == 403
    assert "not an assigned member" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 4. Cross-Organization Multi-Tenant Isolation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_cross_organization_access_returns_404(
    pg_client: httpx.AsyncClient,
    pg_external_laboratory: Laboratory,
    pg_user_headers: dict,
):
    """
    Attempting to access a laboratory belonging to a different organization
    must return HTTP 404 Not Found (tenant concealment policy).
    """
    res = await pg_client.get(
        f"/api/v1/laboratories/{pg_external_laboratory.id}",
        headers=pg_user_headers,
    )
    assert res.status_code == 404


# ---------------------------------------------------------------------------
# 5. Unauthorized Baseline Review Override
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_unauthorized_technician_override_returns_403(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_membership: LaboratoryMembership,
    pg_user_headers: dict,
):
    """A lab technician attempting an epidemiological review override must be rejected with HTTP 403."""
    rev_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        total_tested=60,
        total_resistant=6,
        baseline_probability=0.10,
        integrity_status=BaselineEligibilityStatus.REVIEW.value,
    )
    pg_session.add(rev_baseline)
    await pg_session.flush()

    res = await pg_client.post(
        f"/api/v1/baselines/{rev_baseline.id}/override",
        json={"justification": "Attempted technician override without supervisor authorization."},
        headers=pg_user_headers,
    )
    assert res.status_code == 403


# ---------------------------------------------------------------------------
# 6. Detection with REJECTED Baseline Strictly Blocked
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_detection_with_rejected_baseline_returns_400(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_admin_headers: dict,
):
    """Executing sequential detection against a REJECTED baseline must be rejected with HTTP 400."""
    rej_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=2,  # < 6 months -> structural failure
        missing_observations_count=10,
        total_tested=20,
        total_resistant=2,
        integrity_status=BaselineEligibilityStatus.REJECTED.value,
    )
    pg_session.add(rej_baseline)
    await pg_session.flush()

    res = await pg_client.post(
        "/api/v1/detection/execute",
        json={"baseline_assessment_id": str(rej_baseline.id)},
        headers=pg_admin_headers,
    )
    assert res.status_code == 400
    assert "rejected" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 7. Detection with Unapproved REVIEW Baseline Blocked
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_detection_with_unapproved_review_baseline_returns_400(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_admin_headers: dict,
):
    """Executing sequential detection against a REVIEW baseline without override approval must fail with HTTP 400."""
    rev_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        total_tested=60,
        total_resistant=6,
        baseline_probability=0.10,
        integrity_status=BaselineEligibilityStatus.REVIEW.value,
        is_override_approved=False,
    )
    pg_session.add(rev_baseline)
    await pg_session.flush()

    res = await pg_client.post(
        "/api/v1/detection/execute",
        json={"baseline_assessment_id": str(rev_baseline.id)},
        headers=pg_admin_headers,
    )
    assert res.status_code == 400
    assert "review" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 8. Invalid Alert Status Transitions
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_alert_dismiss_without_reason_returns_400(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_admin_headers: dict,
):
    """Transitioning alert status to DISMISSED without a non-empty dismissal_reason must return HTTP 400."""
    baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        total_tested=600,
        total_resistant=60,
        baseline_probability=0.10,
        integrity_status=BaselineEligibilityStatus.ACCEPTED.value,
    )
    pg_session.add(baseline)
    await pg_session.flush()

    run = DetectionRun(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        baseline_assessment_id=baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-06",
        detector_name="BinomialLikelihoodRatioCUSUM",
        delta_parameter=0.10,
        h_threshold_parameter=8.0,
        scored_months_count=6,
        total_alerts_count=1,
        executed_at=datetime.now(timezone.utc),
    )
    pg_session.add(run)
    await pg_session.flush()

    alert = SurveillanceAlert(
        id=uuid.uuid4(),
        detection_run_id=run.id,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        alert_month="2024-04",
        month_index=15,
        cusum_score=8.75,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=18,
        observed_proportion=0.36,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=AlertStatus.NEW.value,
    )
    pg_session.add(alert)
    await pg_session.flush()

    # Empty dismissal reason
    res = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "DISMISSED", "dismissal_reason": "   "},
        headers=pg_admin_headers,
    )
    assert res.status_code == 400
    assert "mandatory" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 9. Missing Resource Identifiers Return 404
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_missing_resource_ids_return_404(
    pg_client: httpx.AsyncClient,
    pg_admin_headers: dict,
):
    """Querying non-existent UUIDs for baselines, detection runs, or alerts must return HTTP 404."""
    random_id = uuid.uuid4()

    res_base = await pg_client.get(f"/api/v1/baselines/{random_id}", headers=pg_admin_headers)
    assert res_base.status_code == 404

    res_run = await pg_client.get(f"/api/v1/detection/runs/{random_id}", headers=pg_admin_headers)
    assert res_run.status_code == 404

    res_alert = await pg_client.get(f"/api/v1/alerts/{random_id}", headers=pg_admin_headers)
    assert res_alert.status_code == 404

