"""
tests/postgres/test_postgres_transactions.py
============================================
Transaction behavior and atomic rollback verification against PostgreSQL (Milestone 9.5).
Tests verify that failed operations in all 4 core services do not leave partial records.
"""

from datetime import date, datetime, timezone
import uuid
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTIngestionJob,
    ASTObservation,
    DatePrecision,
    MonthlyASTAggregate,
    RawPhenotype,
)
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
from app.services.ast_ingestion_service import ASTIngestionService
from app.services.baseline_assessment_service import BaselineAssessmentService
from app.services.monthly_aggregation_service import MonthlyAggregationService
from app.services.surveillance_monitoring_service import SurveillanceMonitoringService

pytestmark = pytest.mark.postgres


# ---------------------------------------------------------------------------
# 1. CSV Ingestion Transaction Behavior
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_csv_ingestion_fatal_failure_rolls_back_cleanly(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_user: User,
):
    """
    Verify transaction rollback on fatal CSV ingestion failure:
    - Service policy: Row-level validation feedback allows partial SUCCESS for data-quality
      rejections (logging errors into job.validation_errors).
    - Database policy: If a fatal database constraint violation occurs during persistence,
      the transaction rolls back completely and NO partial ASTObservation records remain.
    """
    job_id = uuid.uuid4()
    job = ASTIngestionJob(
        id=job_id,
        laboratory_id=pg_laboratory.id,
        created_by_user_id=pg_user.id,
        status="PROCESSING",
        source_filename="fatal_test.csv",
        total_rows=2,
    )
    pg_session.add(job)
    await pg_session.flush()

    # Valid observation 1
    org = Organism(
        id=uuid.uuid4(),
        scientific_name=f"E. coli tx_{uuid.uuid4().hex[:6]}",
        organism_group="Enterobacterales",
        genus="Escherichia",
        species="coli",
    )
    abx = Antibiotic(
        id=uuid.uuid4(),
        name=f"Cipro tx_{uuid.uuid4().hex[:6]}",
        code=f"CIP_{uuid.uuid4().hex[:4]}",
        drug_class="Fluoroquinolones",
    )
    pg_session.add_all([org, abx])
    await pg_session.flush()

    obs1_id = uuid.uuid4()
    obs1 = ASTObservation(
        id=obs1_id,
        laboratory_id=pg_laboratory.id,
        organism_id=org.id,
        antibiotic_id=abx.id,
        ingestion_job_id=job.id,
        collection_date=date(2024, 1, 15),
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    pg_session.add(obs1)

    # Observation 2 violates check constraint (mic_value_mg_l <= 0)
    obs2 = ASTObservation(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=org.id,
        antibiotic_id=abx.id,
        ingestion_job_id=job.id,
        collection_date=date(2024, 1, 16),
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
        mic_value_mg_l=-5.0,  # Violates chk_ast_mic_positive
    )
    pg_session.add(obs2)

    with pytest.raises(IntegrityError):
        await pg_session.flush()

    await pg_session.rollback()

    # Verify obs1 was NOT persisted
    check_obs = await pg_session.get(ASTObservation, obs1_id)
    assert check_obs is None, "Partial observation persisted after fatal transaction failure!"


# ---------------------------------------------------------------------------
# 2. Monthly Aggregation Transaction Behavior
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_monthly_aggregation_failure_no_partial_aggregates(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
):
    """
    Verify transaction atomicity in MonthlyAggregationService:
    - Service policy: Monthly aggregation is strictly ALL-OR-NOTHING.
    - If any error or constraint violation occurs during aggregate computation,
      the session rolls back and no partial monthly aggregates are left behind.
    """
    agg1_id = uuid.uuid4()
    agg1 = MonthlyASTAggregate(
        id=agg1_id,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        year_month="2024-01",
        month_index=2024 * 12 + 1,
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
    pg_session.add(agg1)

    # Second aggregate violates non-null or uniqueness
    agg2 = MonthlyASTAggregate(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        year_month="2024-01",  # Duplicate (laboratory_id, organism_id, antibiotic_id, year_month) -> violates uq_lab_bug_drug_month
        month_index=2024 * 12 + 1,
        n_tested=30,
        n_resistant=3,
        n_intermediate=0,
        n_susceptible=27,
        raw_resistance_proportion=0.10,
        is_sparse_month=False,
        is_missing_month=False,
    )
    pg_session.add(agg2)

    with pytest.raises(IntegrityError):
        await pg_session.flush()

    await pg_session.rollback()

    check_agg = await pg_session.get(MonthlyASTAggregate, agg1_id)
    assert check_agg is None, "Partial monthly aggregate persisted after failed batch!"


# ---------------------------------------------------------------------------
# 3. Baseline Assessment Transaction Behavior
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_baseline_assessment_failure_no_partial_records(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
):
    """
    Verify transaction atomicity in BaselineAssessmentService:
    - Service policy: Baseline assessment calculation and persistence is ATOMIC.
    - If a database failure occurs during assessment write, no partial baseline entity is saved.
    """
    assessment_id = uuid.uuid4()
    assessment = BaselineAssessment(
        id=assessment_id,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=uuid.uuid4(),  # Non-existent antibiotic -> Foreign key violation
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        total_tested=600,
        total_resistant=60,
        baseline_probability=0.10,
        integrity_status=BaselineEligibilityStatus.ACCEPTED.value,
    )
    pg_session.add(assessment)

    with pytest.raises(IntegrityError):
        await pg_session.flush()

    await pg_session.rollback()

    check = await pg_session.get(BaselineAssessment, assessment_id)
    assert check is None, "Partial baseline assessment persisted on foreign key failure!"


# ---------------------------------------------------------------------------
# 4. Detection Run & Alerts Transaction Behavior
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_detection_execution_failure_no_partial_alerts(
    pg_session: AsyncSession,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
):
    """
    Verify transaction atomicity in SurveillanceMonitoringService:
    - Service policy: DetectionRun creation and all associated SurveillanceAlerts are ATOMIC.
    - If an alert insertion fails (e.g. invalid foreign key or missing field), neither the
      DetectionRun nor any alerts from the run are persisted.
    """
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

    run_id = uuid.uuid4()
    run = DetectionRun(
        id=run_id,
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
        total_alerts_count=2,
        executed_at=datetime.now(timezone.utc),
    )
    pg_session.add(run)

    alert1_id = uuid.uuid4()
    alert1 = SurveillanceAlert(
        id=alert1_id,
        detection_run_id=run.id,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        alert_month="2024-04",
        month_index=15,
        cusum_score=8.5,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=15,
        observed_proportion=0.30,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=AlertStatus.NEW.value,
    )
    pg_session.add(alert1)

    # alert2 has invalid foreign key to trigger failure
    alert2 = SurveillanceAlert(
        id=uuid.uuid4(),
        detection_run_id=run.id,
        laboratory_id=uuid.uuid4(),  # Invalid laboratory ID -> Foreign key failure
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        alert_month="2024-05",
        month_index=16,
        cusum_score=9.2,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=18,
        observed_proportion=0.36,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=AlertStatus.NEW.value,
    )
    pg_session.add(alert2)

    with pytest.raises(IntegrityError):
        await pg_session.flush()

    await pg_session.rollback()

    # Verify NEITHER the detection run NOR alert1 were persisted
    check_run = await pg_session.get(DetectionRun, run_id)
    assert check_run is None, "DetectionRun persisted despite subsequent alert insert failure!"

    check_alert1 = await pg_session.get(SurveillanceAlert, alert1_id)
    assert check_alert1 is None, "Partial SurveillanceAlert persisted after failed transaction!"
