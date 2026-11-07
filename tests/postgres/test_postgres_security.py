"""
tests/postgres/test_postgres_security.py
========================================
Milestone 9.5 Phase E: PostgreSQL Security & Multi-Tenant Isolation Suite.

Verifies against live PostgreSQL 18:
1. Multi-tenant boundary enforcement across every resource tier (AST observations, ingestion jobs,
   baseline assessments, prospective detection runs, and surveillance alerts).
2. Concealment of external organization resources (HTTP 404 rather than 403 to prevent enumeration).
3. Prevention of Insecure Direct Object References (IDORs) when attempting to access or modify
   entities belonging to a different tenant.
4. HTTP Security Headers on live PostgreSQL requests.
"""

from datetime import date, datetime, timezone
import uuid
import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTIngestionJob,
    ASTObservation,
    DatePrecision,
    IngestionJobStatus,
    RawPhenotype,
)
from app.models.laboratory import Laboratory
from app.models.organization import Organization
from app.models.reference import Antibiotic, Organism
from app.models.surveillance import (
    AlertStatus,
    BaselineAssessment,
    BaselineEligibilityStatus,
    DetectionRun,
    SurveillanceAlert,
)
from app.models.user import User

pytestmark = pytest.mark.postgres


@pytest.mark.asyncio
async def test_pg_cross_tenant_observation_isolation(
    pg_client: httpx.AsyncClient,
    pg_external_laboratory: Laboratory,
    pg_user_headers: dict,
):
    """Querying observations for a laboratory in another organization must return HTTP 404."""
    res = await pg_client.get(
        f"/api/v1/ast/observations?laboratory_id={pg_external_laboratory.id}",
        headers=pg_user_headers,
    )
    assert res.status_code == 404
    assert "laboratory not found" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_pg_cross_tenant_single_observation_idor_blocked(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_external_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_user_headers: dict,
):
    """Accessing an observation owned by an external organization via direct ID must return 404."""
    external_obs = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        collection_date=date(2024, 2, 1),
        collection_date_precision=DatePrecision.DAY.value,
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
        is_epidemiological_duplicate=False,
        source_dataset="TEST_EXT",
    )
    pg_session.add(external_obs)
    await pg_session.flush()

    res = await pg_client.get(
        f"/api/v1/ast/observations/{external_obs.id}",
        headers=pg_user_headers,
    )
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_pg_cross_tenant_ingestion_job_idor_blocked(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_external_laboratory: Laboratory,
    pg_user_headers: dict,
):
    """Accessing an ingestion job owned by another organization via direct ID must return 404."""
    external_job = ASTIngestionJob(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
        status=IngestionJobStatus.COMPLETED.value,
        source_filename="ext_data.csv",
        source_format="CSV",
        total_rows=10,
        accepted_rows=10,
        rejected_rows=0,
    )
    pg_session.add(external_job)
    await pg_session.flush()

    res = await pg_client.get(
        f"/api/v1/ast/ingestion-jobs/{external_job.id}",
        headers=pg_user_headers,
    )
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_pg_cross_tenant_baseline_isolation(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_external_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_user_headers: dict,
):
    """
    Assessing, querying, or inspecting baseline assessments for an external organization
    must consistently return HTTP 404.
    """
    # 1. POST /assess on external lab
    res_assess = await pg_client.post(
        "/api/v1/baselines/assess",
        json={
            "laboratory_id": str(pg_external_laboratory.id),
            "organism_id": str(pg_organism.id),
            "antibiotic_id": str(pg_antibiotic.id),
        },
        headers=pg_user_headers,
    )
    assert res_assess.status_code == 404

    # 2. GET /baselines for external lab
    res_list = await pg_client.get(
        f"/api/v1/baselines?laboratory_id={pg_external_laboratory.id}",
        headers=pg_user_headers,
    )
    assert res_list.status_code == 404

    # 3. GET /baselines/{id} direct object access on external baseline
    external_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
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
        trend_detected=False,
        changepoint_detected=False,
        algorithm_version="1.0.0-binomial-cusum",
    )
    pg_session.add(external_baseline)
    await pg_session.flush()

    res_get = await pg_client.get(
        f"/api/v1/baselines/{external_baseline.id}",
        headers=pg_user_headers,
    )
    assert res_get.status_code == 404


@pytest.mark.asyncio
async def test_pg_cross_tenant_detection_run_idor_blocked(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_external_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_user_headers: dict,
):
    """
    Executing or querying detection runs on a baseline belonging to an external organization
    must return HTTP 404.
    """
    ext_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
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
        trend_detected=False,
        changepoint_detected=False,
        algorithm_version="1.0.0-binomial-cusum",
    )
    pg_session.add(ext_baseline)
    await pg_session.flush()

    # Attempt execute
    res_exec = await pg_client.post(
        "/api/v1/detection/execute",
        json={"baseline_assessment_id": str(ext_baseline.id)},
        headers=pg_user_headers,
    )
    assert res_exec.status_code == 404

    # Seed external run
    ext_run = DetectionRun(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        baseline_assessment_id=ext_baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-03",
        detector_name="BinomialLikelihoodRatioCUSUM",
        delta_parameter=0.10,
        h_threshold_parameter=8.0,
        scored_months_count=3,
        total_alerts_count=0,
        run_status="COMPLETED",
        executed_at=datetime.now(timezone.utc),
    )
    pg_session.add(ext_run)
    await pg_session.flush()

    # Attempt direct get
    res_get = await pg_client.get(
        f"/api/v1/detection/runs/{ext_run.id}",
        headers=pg_user_headers,
    )
    assert res_get.status_code == 404


@pytest.mark.asyncio
async def test_pg_cross_tenant_alert_idor_blocked(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_external_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_user_headers: dict,
):
    """Inspecting or updating an alert owned by an external organization must return HTTP 404."""
    ext_baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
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
        trend_detected=False,
        changepoint_detected=False,
        algorithm_version="1.0.0-binomial-cusum",
    )
    pg_session.add(ext_baseline)

    ext_run = DetectionRun(
        id=uuid.uuid4(),
        laboratory_id=pg_external_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        baseline_assessment_id=ext_baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-03",
        detector_name="BinomialLikelihoodRatioCUSUM",
        delta_parameter=0.10,
        h_threshold_parameter=8.0,
        scored_months_count=3,
        total_alerts_count=1,
        run_status="COMPLETED",
        executed_at=datetime.now(timezone.utc),
    )
    pg_session.add(ext_run)

    ext_alert = SurveillanceAlert(
        id=uuid.uuid4(),
        detection_run_id=ext_run.id,
        laboratory_id=pg_external_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        alert_month="2024-02",
        month_index=13,
        cusum_score=8.5,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=20,
        observed_proportion=0.40,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=AlertStatus.NEW.value,
    )
    pg_session.add(ext_alert)
    await pg_session.flush()

    # Attempt GET alert
    res_get = await pg_client.get(
        f"/api/v1/alerts/{ext_alert.id}",
        headers=pg_user_headers,
    )
    assert res_get.status_code == 404

    # Attempt PATCH status
    res_patch = await pg_client.patch(
        f"/api/v1/alerts/{ext_alert.id}/status",
        json={"status": "ACKNOWLEDGED"},
        headers=pg_user_headers,
    )
    assert res_patch.status_code == 404


@pytest.mark.asyncio
async def test_pg_security_headers_present_on_live_postgres(
    pg_client: httpx.AsyncClient,
    pg_user_headers: dict,
):
    """Ensure all responses against live PostgreSQL contain standard defensive HTTP security headers."""
    res = await pg_client.get("/api/v1/users/me", headers=pg_user_headers)
    assert res.status_code == 200

    headers = res.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("X-XSS-Protection") == "0"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
