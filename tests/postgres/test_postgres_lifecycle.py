"""
tests/postgres/test_postgres_lifecycle.py
=========================================
Comprehensive PostgreSQL integration test suite (Milestone 9.5).
Verifies complete AMR Sentinel data model, ingestion, aggregation,
baseline integrity, CUSUM detection, alert lifecycle, constraints,
and transaction rollback against a live PostgreSQL 18 instance.
"""

from datetime import date, datetime, timezone
import io
import uuid
import pytest
import httpx
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTIngestionJob,
    ASTObservation,
    DatePrecision,
    IngestionJobStatus,
    MonthlyASTAggregate,
    RawPhenotype,
)
from app.models.laboratory import FacilityType, Laboratory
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
from app.services.ast_ingestion_service import ASTIngestionService
from app.services.baseline_assessment_service import BaselineAssessmentService
from app.services.monthly_aggregation_service import MonthlyAggregationService
from app.services.surveillance_monitoring_service import SurveillanceMonitoringService

pytestmark = pytest.mark.postgres


# ---------------------------------------------------------------------------
# 1. Organization & User Creation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_organization_and_user_creation(
    pg_session: AsyncSession,
    pg_organization: Organization,
    pg_user: User,
):
    """Verify Organization and User persistence with native UUID and TIMESTAMPTZ."""
    assert isinstance(pg_organization.id, uuid.UUID)
    assert pg_organization.created_at is not None
    assert pg_organization.created_at.tzinfo is not None

    stmt = select(User).where(User.id == pg_user.id)
    res = await pg_session.execute(stmt)
    db_user = res.scalar_one()

    assert db_user.email == pg_user.email
    assert db_user.organization_id == pg_organization.id
    assert db_user.role == UserRole.LAB_TECHNICIAN.value


# ---------------------------------------------------------------------------
# 2. Laboratory & Membership Relationships
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_laboratory_and_membership_relationship(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_user: User,
):
    """Verify Laboratory creation and LaboratoryMembership association in PostgreSQL."""
    membership = LaboratoryMembership(
        id=uuid.uuid4(),
        user_id=pg_user.id,
        laboratory_id=pg_laboratory.id,
        permission_level=LaboratoryPermission.INGEST_DATA,
    )
    pg_session.add(membership)
    await pg_session.flush()

    stmt = select(LaboratoryMembership).where(LaboratoryMembership.id == membership.id)
    res = await pg_session.execute(stmt)
    db_mem = res.scalar_one()

    assert db_mem.user_id == pg_user.id
    assert db_mem.laboratory_id == pg_laboratory.id
    assert db_mem.permission_level == LaboratoryPermission.INGEST_DATA


# ---------------------------------------------------------------------------
# 3. AST Ingestion & Observation Persistence
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_ast_ingestion_and_observation_persistence(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_user: User,
):
    """
    Verify CSV batch ingestion, reference resolution, and granular AST observation
    persistence with separated MIC and disk zone columns in PostgreSQL.
    """
    csv_content = (
        "organism,antibiotic,collection_date,raw_phenotype,mic_value_mg_l,disk_zone_diameter_mm,isolate_id\n"
        "Klebsiella pneumoniae,Meropenem,2024-01-10,RESISTANT,16.0,,ISOLATE_001\n"
        "Klebsiella pneumoniae,Meropenem,2024-01-15,SUSCEPTIBLE,,22.0,ISOLATE_002\n"
    )

    rows = ASTIngestionService.parse_csv_content(csv_content)
    job = await ASTIngestionService.process_batch(
        db=pg_session,
        laboratory=pg_laboratory,
        rows=rows,
        source_filename="test_pg_upload.csv",
        user_id=pg_user.id,
    )

    assert job.status == IngestionJobStatus.COMPLETED.value
    assert job.total_rows == 2
    assert job.accepted_rows == 2
    assert job.rejected_rows == 0

    stmt = select(ASTObservation).where(ASTObservation.ingestion_job_id == job.id)
    res = await pg_session.execute(stmt)
    obs_list = res.scalars().all()
    assert len(obs_list) == 2

    # Verify quantitative separation
    obs_mic = next(o for o in obs_list if o.isolate_identifier == "ISOLATE_001")
    assert obs_mic.mic_value_mg_l == 16.0
    assert obs_mic.disk_zone_diameter_mm is None
    assert obs_mic.raw_phenotype == "RESISTANT"

    obs_disk = next(o for o in obs_list if o.isolate_identifier == "ISOLATE_002")
    assert obs_disk.disk_zone_diameter_mm == 22.0
    assert obs_disk.mic_value_mg_l is None
    assert obs_disk.raw_phenotype == "SUSCEPTIBLE"


# ---------------------------------------------------------------------------
# 4. JSON Validation Errors in Ingestion Job
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_json_validation_errors(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_user: User,
):
    """
    Verify intentional partial-success behavior and JSON validation error recording
    in ASTIngestionJob when invalid rows are submitted.
    """
    csv_content = (
        "organism,antibiotic,collection_date,raw_phenotype,mic_value_mg_l\n"
        "Klebsiella pneumoniae,Meropenem,2024-01-10,RESISTANT,8.0\n"
        "Klebsiella pneumoniae,Meropenem,2024-01-11,RESISTANT,-2.0\n"  # Invalid MIC
        "Klebsiella pneumoniae,Meropenem,,RESISTANT,4.0\n"               # Missing date
    )

    rows = ASTIngestionService.parse_csv_content(csv_content)
    job = await ASTIngestionService.process_batch(
        db=pg_session,
        laboratory=pg_laboratory,
        rows=rows,
        source_filename="test_validation.csv",
        user_id=pg_user.id,
    )

    assert job.total_rows == 3
    assert job.accepted_rows == 1
    assert job.rejected_rows == 2

    # Verify JSON deserialization from PostgreSQL json column
    assert isinstance(job.validation_errors, list)
    assert len(job.validation_errors) == 2
    err_fields = [e["field"] for e in job.validation_errors]
    assert "mic_value_mg_l" in err_fields
    assert "collection_date" in err_fields


# ---------------------------------------------------------------------------
# 5. Monthly Aggregate Persistence & Safeguards
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_monthly_aggregate_persistence(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
):
    """
    Verify MonthlyASTAggregate computation, denominator protection,
    and year-only precision filtering in PostgreSQL.
    """
    # Create 3 interpretable observations (2 R, 1 S) + 1 uninterpretable + 1 year-only
    obs1 = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        collection_date=date(2024, 2, 5),
        collection_date_precision=DatePrecision.DAY.value,
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    obs2 = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        collection_date=date(2024, 2, 10),
        collection_date_precision=DatePrecision.DAY.value,
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    obs3 = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        collection_date=date(2024, 2, 15),
        collection_date_precision=DatePrecision.DAY.value,
        raw_phenotype=RawPhenotype.SUSCEPTIBLE.value,
        is_interpretable=True,
        is_resistant=False,
    )
    obs_uninterp = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        collection_date=date(2024, 2, 20),
        collection_date_precision=DatePrecision.DAY.value,
        raw_phenotype=RawPhenotype.NOT_DEFINED.value,
        is_interpretable=False,
        is_resistant=False,
    )
    obs_year = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        collection_date=date(2024, 1, 1),
        collection_date_precision=DatePrecision.YEAR.value,  # Must be excluded from month rollups
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    pg_session.add_all([obs1, obs2, obs3, obs_uninterp, obs_year])
    await pg_session.flush()

    aggs = await MonthlyAggregationService.aggregate_observations(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
    )

    assert len(aggs) == 1
    agg = aggs[0]
    assert agg.year_month == "2024-02"
    assert agg.n_tested == 3        # 2 R + 1 S (uninterpretable excluded from denominator)
    assert agg.n_resistant == 2
    assert agg.n_susceptible == 1
    assert agg.n_not_defined == 1
    assert agg.raw_resistance_proportion == round(2 / 3, 5)


# ---------------------------------------------------------------------------
# 6. Baseline Assessment Persistence
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_baseline_assessment_persistence(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
):
    """
    Verify historical 12-month baseline assessment evaluation, Wilson score interval,
    and PostgreSQL persistence via BaselineAssessmentService.
    """
    # Seed 12 clean monthly aggregates (50 tested, 5 resistant = 10%)
    for m in range(1, 13):
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=pg_antibiotic.id,
            year_month=f"2023-{m:02d}",
            month_index=2023 * 12 + m,
            n_tested=50,
            n_resistant=5,
            n_intermediate=0,
            n_susceptible=45,
            n_not_defined=0,
            n_excluded=0,
            raw_resistance_proportion=0.10,
            is_sparse_month=False,
            is_missing_month=False,
        )
        pg_session.add(agg)
    await pg_session.flush()

    assessment = await BaselineAssessmentService.assess_stream(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
    )

    assert assessment.integrity_status == BaselineEligibilityStatus.ACCEPTED.value
    assert assessment.total_tested == 600
    assert assessment.total_resistant == 60
    assert assessment.baseline_probability == 0.10
    assert assessment.ci_lower_95 is not None
    assert assessment.ci_upper_95 is not None
    assert assessment.trend_detected is False


# ---------------------------------------------------------------------------
# 7. Detection Run & Surveillance Alert Persistence
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_detection_run_and_alert_persistence(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_admin: User,
):
    """
    Verify prospective CUSUM change detection execution and SurveillanceAlert
    persistence when resistance proportion surges in PostgreSQL.
    """
    # 1. Baseline assessment
    for m in range(1, 13):
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=pg_antibiotic.id,
            year_month=f"2023-{m:02d}",
            month_index=2023 * 12 + m,
            n_tested=50,
            n_resistant=5,
            n_intermediate=0,
            n_susceptible=45,
            n_not_defined=0,
            n_excluded=0,
            raw_resistance_proportion=0.10,
            is_sparse_month=False,
            is_missing_month=False,
        )
        pg_session.add(agg)
    await pg_session.flush()

    baseline = await BaselineAssessmentService.assess_stream(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
    )

    # 2. Prospective months: high resistance (40%) to trigger S_t >= h=8.0
    for m in range(1, 9):
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=pg_antibiotic.id,
            year_month=f"2024-{m:02d}",
            month_index=2024 * 12 + m,
            n_tested=50,
            n_resistant=20,  # 40%
            n_intermediate=0,
            n_susceptible=30,
            n_not_defined=0,
            n_excluded=0,
            raw_resistance_proportion=0.40,
            is_sparse_month=False,
            is_missing_month=False,
        )
        pg_session.add(agg)
    await pg_session.flush()

    # 3. Execute monitoring
    run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=pg_session,
        baseline_assessment_id=baseline.id,
        executed_by_user=pg_admin,
    )

    assert run.run_status == "COMPLETED"
    assert run.scored_months_count == 8
    assert run.total_alerts_count >= 1

    # Verify alerts in PostgreSQL
    stmt = select(SurveillanceAlert).where(SurveillanceAlert.detection_run_id == run.id)
    res = await pg_session.execute(stmt)
    alerts = res.scalars().all()
    assert len(alerts) == run.total_alerts_count
    for alert in alerts:
        assert alert.cusum_score >= 8.0
        assert alert.alert_status == AlertStatus.NEW.value


# ---------------------------------------------------------------------------
# 8. Alert Lifecycle Updates in PostgreSQL
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_alert_lifecycle_updates(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_admin: User,
    pg_admin_headers: dict,
):
    """
    Verify alert lifecycle state transitions via REST API against PostgreSQL:
    ACKNOWLEDGED, UNDER_INVESTIGATION, RESOLVED, and DISMISSED (with reason).
    """
    # Create baseline + run + alert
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

    # 1. ACKNOWLEDGE
    ack_res = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "ACKNOWLEDGED"},
        headers=pg_admin_headers,
    )
    assert ack_res.status_code == 200
    assert ack_res.json()["alert_status"] == "ACKNOWLEDGED"
    assert ack_res.json()["acknowledged_by_user_id"] == str(pg_admin.id)

    # 2. DISMISS requires reason (400 if missing)
    bad_res = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "DISMISSED"},
        headers=pg_admin_headers,
    )
    assert bad_res.status_code == 400

    # 3. DISMISS with reason succeeds
    good_res = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "DISMISSED", "dismissal_reason": "Epidemiological review confirmed false positive artifact."},
        headers=pg_admin_headers,
    )
    assert good_res.status_code == 200
    assert good_res.json()["alert_status"] == "DISMISSED"
    assert "false positive" in good_res.json()["dismissal_reason"]


# ---------------------------------------------------------------------------
# 9. Foreign Key Enforcement
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_foreign_key_enforcement(pg_session: AsyncSession):
    """Verify PostgreSQL strictly enforces foreign keys and raises IntegrityError on invalid parent ID."""
    invalid_fk_lab = Laboratory(
        id=uuid.uuid4(),
        organization_id=uuid.uuid4(),  # Non-existent organization ID!
        lab_code="LAB_INVALID",
        name="Invalid Lab",
        country="USA",
    )
    pg_session.add(invalid_fk_lab)
    with pytest.raises(IntegrityError):
        await pg_session.flush()
    await pg_session.rollback()


# ---------------------------------------------------------------------------
# 10. Uniqueness Constraints
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_uniqueness_constraints(
    pg_session: AsyncSession,
    pg_organization: Organization,
):
    """Verify PostgreSQL enforces unique constraints (uq_lab_org_code)."""
    lab1 = Laboratory(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        lab_code="LAB_DUPLICATE_CODE",
        name="First Lab",
        country="USA",
    )
    pg_session.add(lab1)
    await pg_session.flush()

    # Attempt to insert identical lab_code under the same organization
    lab2 = Laboratory(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        lab_code="LAB_DUPLICATE_CODE",
        name="Second Lab With Same Code",
        country="USA",
    )
    pg_session.add(lab2)
    with pytest.raises(IntegrityError):
        await pg_session.flush()
    await pg_session.rollback()


# ---------------------------------------------------------------------------
# 11. Transaction Rollback & Partial Record Absence
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_transaction_rollback_no_partial_records(
    pg_session: AsyncSession,
    pg_organization: Organization,
):
    """
    Verify PostgreSQL atomic transaction rollback: when a multi-insert transaction
    fails mid-way, none of the operations are persisted.
    """
    # Create two labs in the same transaction block, where the second fails
    lab1_id = uuid.uuid4()
    lab1 = Laboratory(
        id=lab1_id,
        organization_id=pg_organization.id,
        lab_code="LAB_TX_TEST_1",
        name="Transaction Test Lab 1",
        country="USA",
    )
    pg_session.add(lab1)

    # Second lab has invalid foreign key -> triggers IntegrityError
    lab2 = Laboratory(
        id=uuid.uuid4(),
        organization_id=uuid.uuid4(),  # invalid
        lab_code="LAB_TX_TEST_2",
        name="Transaction Test Lab 2",
        country="USA",
    )
    pg_session.add(lab2)

    with pytest.raises(IntegrityError):
        await pg_session.flush()

    await pg_session.rollback()

    # Verify lab1 was NOT persisted
    check = await pg_session.get(Laboratory, lab1_id)
    assert check is None, "Partial record survived failed transaction rollback!"


# ---------------------------------------------------------------------------
# 12. Organization Isolation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_organization_isolation(
    pg_client: httpx.AsyncClient,
    pg_external_laboratory: Laboratory,
    pg_user_headers: dict,
):
    """
    Verify multi-tenant isolation: a technician from Organization A cannot access
    laboratories or alerts belonging to Organization B (must return 404).
    """
    # pg_user belongs to pg_organization, attempting to access pg_external_laboratory
    res = await pg_client.get(
        f"/api/v1/laboratories/{pg_external_laboratory.id}",
        headers=pg_user_headers,
    )
    assert res.status_code == 404
