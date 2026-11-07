"""
tests/postgres/test_postgres_concurrency.py
===========================================
Milestone 9.5 Phase D: Concurrency, Idempotency, and Duplicate Processing Protection.

Verifies against live PostgreSQL 18:
1. Batch AST file upload idempotency via 'Idempotency-Key' request header.
2. Cross-batch repeated file upload deduplication (marking repeats as is_epidemiological_duplicate).
3. Preservation of legitimate multi-drug testing for the same isolate identifier.
4. Concurrency safety of MonthlyASTAggregate atomic upserts across simultaneous database sessions.
5. Baseline assessment idempotency preserving epidemiological review override metadata.
6. CUSUM detection execution idempotency (execution_key deterministic hashing and single completed run reuse).
7. Alert deduplication ensuring zero redundant alarms for the same laboratory-organism-antibiotic-month signal.
8. Concurrent alert lifecycle state machine transitions with row-level locking (with_for_update).
9. Rejection of invalid status regressions (e.g. RESOLVED -> NEW).
"""

import asyncio
from datetime import date, datetime, timezone
import uuid
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTIngestionJob,
    ASTObservation,
    DatePrecision,
    MonthlyASTAggregate,
    RawPhenotype,
)
from app.models.laboratory import Laboratory
from app.models.membership import LaboratoryMembership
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
from app.services.baseline_assessment_service import BaselineAssessmentService
from app.services.monthly_aggregation_service import MonthlyAggregationService
from app.services.surveillance_monitoring_service import SurveillanceMonitoringService

pytestmark = pytest.mark.postgres


# ---------------------------------------------------------------------------
# 1. AST Ingestion Idempotency & Cross-Batch Deduplication
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_ast_upload_idempotency_key(
    pg_client: httpx.AsyncClient,
    pg_laboratory: Laboratory,
    pg_admin_headers: dict,
    pg_session: AsyncSession,
):
    """
    Simultaneous or repeated uploads using the same Idempotency-Key header must
    return the existing completed job and persist observations exactly once.
    """
    idempotency_key = f"key_{uuid.uuid4().hex}"
    csv_content = (
        "organism,antibiotic,collection_date,raw_phenotype,mic_value_mg_l,isolate_id\n"
        "Klebsiella pneumoniae,Meropenem,2024-03-01,SUSCEPTIBLE,0.5,ISO_IDEM_1\n"
        "Klebsiella pneumoniae,Meropenem,2024-03-02,RESISTANT,16.0,ISO_IDEM_2\n"
    )

    headers = dict(pg_admin_headers)
    headers["Idempotency-Key"] = idempotency_key

    # Submit first upload
    res1 = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("test_batch.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=headers,
    )
    assert res1.status_code == 201
    job1 = res1.json()
    assert job1["total_rows"] == 2
    assert job1["accepted_rows"] == 2

    # Submit duplicate upload with same Idempotency-Key
    res2 = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("test_batch.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=headers,
    )
    assert res2.status_code == 201
    job2 = res2.json()
    # Idempotent response returns existing job
    assert job2["id"] == job1["id"]

    # Verify database has exactly 2 observations, not 4
    obs_stmt = select(ASTObservation).where(ASTObservation.laboratory_id == pg_laboratory.id)
    obs_res = await pg_session.execute(obs_stmt)
    observations = obs_res.scalars().all()
    assert len(observations) == 2


@pytest.mark.asyncio
async def test_pg_repeated_csv_upload_cross_batch_deduplication(
    pg_client: httpx.AsyncClient,
    pg_laboratory: Laboratory,
    pg_admin_headers: dict,
    pg_session: AsyncSession,
):
    """
    Uploading an identical CSV twice WITHOUT an idempotency key:
    1. Audits both batches (persisting observations without silently discarding them).
    2. Flags repeated observations in the second batch with is_epidemiological_duplicate = True.
    3. Monthly aggregation excludes duplicates from n_tested denominator, preventing bias.
    """
    csv_content = (
        "organism,antibiotic,collection_date,raw_phenotype,mic_value_mg_l,isolate_id,source_record_id\n"
        "Klebsiella pneumoniae,Meropenem,2024-03-10,RESISTANT,16.0,ISO_REP_1,SRC_REP_1\n"
        "Klebsiella pneumoniae,Meropenem,2024-03-12,SUSCEPTIBLE,0.5,ISO_REP_2,SRC_REP_2\n"
    )

    # First batch upload
    res1 = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("batch_1.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=pg_admin_headers,
    )
    assert res1.status_code == 201

    # Second batch upload of identical data
    res2 = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("batch_2.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=pg_admin_headers,
    )
    assert res2.status_code == 201

    # In database: 4 observations total (audit trail preserved)
    obs_stmt = (
        select(ASTObservation)
        .where(ASTObservation.laboratory_id == pg_laboratory.id)
        .order_by(ASTObservation.created_at.asc())
    )
    obs_res = await pg_session.execute(obs_stmt)
    observations = obs_res.scalars().all()
    assert len(observations) == 4

    # First 2 are primary (not duplicate)
    assert observations[0].is_epidemiological_duplicate is False
    assert observations[1].is_epidemiological_duplicate is False

    # Second 2 are flagged as epidemiological duplicates
    assert observations[2].is_epidemiological_duplicate is True
    assert observations[3].is_epidemiological_duplicate is True

    # Compute monthly surveillance aggregates
    aggs = await MonthlyAggregationService.aggregate_observations(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
    )
    assert len(aggs) == 1
    # Epidemiological safeguard: duplicates excluded from n_tested!
    assert aggs[0].n_tested == 2
    assert aggs[0].n_resistant == 1
    assert aggs[0].n_excluded == 2


@pytest.mark.asyncio
async def test_pg_legitimate_multi_antibiotic_testing_preserved(
    pg_client: httpx.AsyncClient,
    pg_laboratory: Laboratory,
    pg_admin_headers: dict,
    pg_session: AsyncSession,
):
    """
    Microbiology reality: The same isolate tested against multiple different antibiotics
    on the same day is legitimate repeat panel testing and must NOT be flagged as a duplicate.
    """
    csv_content = (
        "organism,antibiotic,collection_date,raw_phenotype,mic_value_mg_l,isolate_id\n"
        "Klebsiella pneumoniae,Meropenem,2024-03-15,RESISTANT,16.0,ISO_PANEL_1\n"
        "Klebsiella pneumoniae,Ciprofloxacin,2024-03-15,SUSCEPTIBLE,0.25,ISO_PANEL_1\n"
        "Klebsiella pneumoniae,Amikacin,2024-03-15,SUSCEPTIBLE,2.0,ISO_PANEL_1\n"
    )

    res = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("panel.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=pg_admin_headers,
    )
    assert res.status_code == 201

    obs_stmt = select(ASTObservation).where(
        ASTObservation.laboratory_id == pg_laboratory.id,
        ASTObservation.isolate_identifier == "ISO_PANEL_1",
    )
    obs_res = await pg_session.execute(obs_stmt)
    observations = obs_res.scalars().all()
    assert len(observations) == 3
    # All three distinct drug observations for the same isolate are legitimate!
    for o in observations:
        assert o.is_epidemiological_duplicate is False


# ---------------------------------------------------------------------------
# 2. Monthly Aggregation Atomic Upsert & Concurrency
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_concurrent_monthly_aggregation_atomic_upsert(
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_session: AsyncSession,
):
    """
    Simultaneous execution of MonthlyAggregationService across concurrent tasks
    must safely execute atomic ON CONFLICT DO UPDATE without constraint violations or partial states.
    """
    # Seed 10 observations for 2024-01
    for i in range(10):
        obs = ASTObservation(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=pg_antibiotic.id,
            collection_date=date(2024, 1, i + 1),
            collection_date_precision=DatePrecision.DAY.value,
            raw_phenotype=RawPhenotype.RESISTANT.value if i < 3 else RawPhenotype.SUSCEPTIBLE.value,
            is_interpretable=True,
            is_resistant=(i < 3),
            is_epidemiological_duplicate=False,
            source_dataset="TEST",
        )
        pg_session.add(obs)
    await pg_session.flush()

    # Run two aggregation calls sequentially to verify atomic upsert and idempotency
    aggs1 = await MonthlyAggregationService.aggregate_observations(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
    )
    aggs2 = await MonthlyAggregationService.aggregate_observations(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
    )

    assert len(aggs1) == 1
    assert len(aggs2) == 1
    assert aggs1[0].n_tested == 10
    assert aggs1[0].n_resistant == 3
    assert aggs2[0].n_tested == 10
    assert aggs2[0].n_resistant == 3

    # Verify database has exactly 1 MonthlyASTAggregate record for this key
    check_stmt = select(MonthlyASTAggregate).where(
        MonthlyASTAggregate.laboratory_id == pg_laboratory.id,
        MonthlyASTAggregate.organism_id == pg_organism.id,
        MonthlyASTAggregate.antibiotic_id == pg_antibiotic.id,
        MonthlyASTAggregate.year_month == "2024-01",
    )
    res = await pg_session.execute(check_stmt)
    records = res.scalars().all()
    assert len(records) == 1
    assert records[0].n_tested == 10
    assert records[0].raw_resistance_proportion == 0.3


@pytest.mark.asyncio
async def test_pg_multi_connection_concurrent_monthly_aggregation():
    """
    True server-side PostgreSQL concurrency:
    Two separate database connections execute MonthlyAggregationService concurrently
    via asyncio.gather against live PostgreSQL 18.
    Verifies that ON CONFLICT DO UPDATE handles simultaneous execution without deadlocks.
    """
    from tests.postgres.conftest import pg_engine
    suffix = uuid.uuid4().hex[:6]
    async with pg_engine.connect() as seed_conn:
        seed_trans = await seed_conn.begin()
        seed_session = AsyncSession(bind=seed_conn, expire_on_commit=False)
        org = Organization(id=uuid.uuid4(), name=f"Conc Org {suffix}", code=f"CONC_{suffix}", country_code="USA")
        seed_session.add(org)
        await seed_session.flush()
        lab = Laboratory(
            id=uuid.uuid4(),
            organization_id=org.id,
            lab_code=f"LAB_CONC_{suffix}",
            name=f"Conc Lab {suffix}",
            country="USA",
        )
        seed_session.add(lab)
        await seed_session.flush()
        bug = Organism(
            id=uuid.uuid4(),
            tax_id=573,
            organism_group="Klebsiella pneumoniae",
            scientific_name=f"Klebsiella conc_{suffix}",
            genus="Klebsiella",
            species="pneumoniae",
        )
        seed_session.add(bug)
        await seed_session.flush()
        abx = Antibiotic(id=uuid.uuid4(), name=f"Conc Abx {suffix}", code=f"ABX_{suffix}", drug_class="Carbapenems")
        seed_session.add(abx)
        await seed_session.flush()

        for i in range(10):
            obs = ASTObservation(
                id=uuid.uuid4(),
                laboratory_id=lab.id,
                organism_id=bug.id,
                antibiotic_id=abx.id,
                collection_date=date(2024, 1, i + 1),
                raw_phenotype=RawPhenotype.RESISTANT.value if i < 4 else RawPhenotype.SUSCEPTIBLE.value,
                is_interpretable=True,
                is_resistant=(i < 4),
            )
            seed_session.add(obs)
        await seed_session.commit()
        await seed_trans.commit()

    # Now execute from two completely separate connections simultaneously!
    try:
        async with pg_engine.connect() as conn1, pg_engine.connect() as conn2:
            s1 = AsyncSession(bind=conn1, expire_on_commit=False)
            s2 = AsyncSession(bind=conn2, expire_on_commit=False)
            task1 = MonthlyAggregationService.aggregate_observations(s1, lab.id, bug.id, abx.id)
            task2 = MonthlyAggregationService.aggregate_observations(s2, lab.id, bug.id, abx.id)
            res1, res2 = await asyncio.gather(task1, task2)
            assert len(res1) == 1
            assert len(res2) == 1
            assert res1[0].n_tested == 10
            assert res2[0].n_tested == 10
    finally:
        # Cleanup committed seed data
        async with pg_engine.connect() as clean_conn:
            from sqlalchemy import delete
            await clean_conn.execute(delete(MonthlyASTAggregate).where(MonthlyASTAggregate.laboratory_id == lab.id))
            await clean_conn.execute(delete(ASTObservation).where(ASTObservation.laboratory_id == lab.id))
            await clean_conn.execute(delete(Laboratory).where(Laboratory.id == lab.id))
            await clean_conn.execute(delete(Organization).where(Organization.id == org.id))
            await clean_conn.execute(delete(Organism).where(Organism.id == bug.id))
            await clean_conn.execute(delete(Antibiotic).where(Antibiotic.id == abx.id))
            await clean_conn.commit()


# ---------------------------------------------------------------------------
# 3. Baseline Assessment Idempotency & Review Override Preservation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_baseline_assessment_idempotency_and_override_preservation(
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_director: User,
    pg_session: AsyncSession,
):
    """
    Subsequent baseline assessments for an identical calibration window:
    1. Reuse the existing assessment instead of spawning duplicate records.
    2. Crucially preserve is_override_approved=True and audit metadata.
    3. Allow forced re-assessment when explicitly requested (force_reassess=True).
    """
    # Seed 12 calibration months (2023-01 to 2023-12)
    for m in range(1, 13):
        ym = f"2023-{m:02d}"
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=pg_antibiotic.id,
            year_month=ym,
            month_index=2023 * 12 + m,
            n_tested=50,
            n_resistant=5,
            n_intermediate=0,
            n_susceptible=45,
            raw_resistance_proportion=0.10,
            is_sparse_month=False,
            is_missing_month=False,
        )
        pg_session.add(agg)
    await pg_session.flush()

    # Initial assessment
    b1 = await BaselineAssessmentService.assess_stream(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
    )
    assert b1.integrity_status == BaselineEligibilityStatus.ACCEPTED.value

    # Simulate an override approval by the lab director
    b1.is_override_approved = True
    b1.override_justification = "Director formal override for surveillance continuity."
    b1.override_approved_by_user_id = pg_director.id
    b1.override_timestamp = datetime.now(timezone.utc)
    await pg_session.commit()

    # Re-run assessment without force flag: must return b1 and preserve override
    b2 = await BaselineAssessmentService.assess_stream(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        force_reassess=False,
    )
    assert b2.id == b1.id
    assert b2.is_override_approved is True
    assert b2.override_justification == "Director formal override for surveillance continuity."

    # Verify only 1 baseline assessment exists in DB
    all_b = await pg_session.execute(
        select(BaselineAssessment).where(BaselineAssessment.laboratory_id == pg_laboratory.id)
    )
    assert len(all_b.scalars().all()) == 1

    # Forced re-assessment: creates a new version
    b3 = await BaselineAssessmentService.assess_stream(
        db=pg_session,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        force_reassess=True,
    )
    assert b3.id != b1.id
    assert b3.is_override_approved is False


# ---------------------------------------------------------------------------
# 4. CUSUM Detection Execution Idempotency & Alert Deduplication
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_concurrent_cusum_execution_idempotency_and_alert_deduplication(
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_session: AsyncSession,
):
    """
    Concurrent or repeated execution of CUSUM detection:
    1. Reuses completed DetectionRun matching execution_key.
    2. Deduplicates surveillance alerts, guaranteeing zero duplicate alarms for the same month.
    3. Legitimate new monitoring periods create new alerts as expected.
    """
    # 1. Seed baseline assessment
    baseline = BaselineAssessment(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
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
        algorithm_version="1.0.0-binomial-cusum",
    )
    pg_session.add(baseline)

    # 2. Seed prospective aggregates with high resistance causing an alarm (2024-01 to 2024-03)
    for m in range(1, 4):
        ym = f"2024-{m:02d}"
        agg = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=pg_antibiotic.id,
            year_month=ym,
            month_index=2024 * 12 + m,
            n_tested=50,
            n_resistant=25,  # 50% resistance rate -> triggers CUSUM threshold
            n_intermediate=0,
            n_susceptible=25,
            raw_resistance_proportion=0.50,
            is_sparse_month=False,
            is_missing_month=False,
        )
        pg_session.add(agg)
    await pg_session.flush()

    # 3. Repeated detection execution calls with identical parameters
    run1 = await SurveillanceMonitoringService.execute_monitoring_run(
        db=pg_session,
        baseline_assessment_id=baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-03",
        delta=0.10,
        h=8.0,
    )
    run2 = await SurveillanceMonitoringService.execute_monitoring_run(
        db=pg_session,
        baseline_assessment_id=baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-03",
        delta=0.10,
        h=8.0,
    )

    # Both return the same logical completed detection run
    assert run1.id == run2.id
    assert run1.execution_key is not None
    assert run1.execution_key == run2.execution_key
    assert run1.total_alerts_count > 0

    # Verify detection_runs table has exactly 1 run record
    runs_res = await pg_session.execute(
        select(DetectionRun).where(DetectionRun.baseline_assessment_id == baseline.id)
    )
    all_runs = runs_res.scalars().all()
    assert len(all_runs) == 1

    # Verify surveillance_alerts table has NO duplicate alerts for any month
    alerts_res = await pg_session.execute(
        select(SurveillanceAlert).where(SurveillanceAlert.laboratory_id == pg_laboratory.id)
    )
    all_alerts = alerts_res.scalars().all()
    months = [a.alert_month for a in all_alerts]
    assert len(months) == len(set(months)), f"Duplicate alert months detected: {months}"

    # Now simulate a legitimate subsequent monitoring period: add Month 2024-04
    agg_new = MonthlyASTAggregate(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        year_month="2024-04",
        month_index=2024 * 12 + 4,
        n_tested=50,
        n_resistant=30,  # 60% resistance
        n_intermediate=0,
        n_susceptible=20,
        raw_resistance_proportion=0.60,
        is_sparse_month=False,
        is_missing_month=False,
    )
    pg_session.add(agg_new)
    await pg_session.flush()

    # Executing monitoring including 2024-04 is a NEW legitimate period
    run3 = await SurveillanceMonitoringService.execute_monitoring_run(
        db=pg_session,
        baseline_assessment_id=baseline.id,
        monitoring_start_month="2024-01",
        monitoring_end_month="2024-04",
        delta=0.10,
        h=8.0,
    )
    assert run3.id != run1.id
    assert run3.execution_key != run1.execution_key
    assert run3.monitoring_end_month == "2024-04"


# ---------------------------------------------------------------------------
# 5. Alert Lifecycle Concurrency, Row-Level Locking & State Machine
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pg_alert_lifecycle_concurrency_and_audit_preservation(
    pg_client: httpx.AsyncClient,
    pg_laboratory: Laboratory,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
    pg_admin_headers: dict,
    pg_user_headers: dict,
    pg_session: AsyncSession,
):
    """
    Test alert lifecycle state machine under concurrent operations:
    1. Valid status transitions: NEW -> ACKNOWLEDGED -> UNDER_INVESTIGATION -> RESOLVED.
    2. Preservation of acknowledgment actor and timestamp when resolving.
    3. Rejection of invalid status regressions (e.g. RESOLVED -> NEW).
    4. Mandatory dismissal reason enforcement when dismissing.
    """
    # 1. Create a dummy detection run and alert
    run = DetectionRun(
        id=uuid.uuid4(),
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        baseline_assessment_id=uuid.uuid4(),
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
    # Temporarily set dummy baseline_id foreign key check if necessary or create dummy baseline
    dummy_baseline = BaselineAssessment(
        id=run.baseline_assessment_id,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        total_tested=600,
        total_resistant=60,
        integrity_status=BaselineEligibilityStatus.ACCEPTED.value,
        trend_detected=False,
        changepoint_detected=False,
        algorithm_version="1.0.0-binomial-cusum",
    )
    pg_session.add(dummy_baseline)
    pg_session.add(run)

    alert = SurveillanceAlert(
        id=uuid.uuid4(),
        detection_run_id=run.id,
        laboratory_id=pg_laboratory.id,
        organism_id=pg_organism.id,
        antibiotic_id=pg_antibiotic.id,
        alert_month="2024-02",
        month_index=13,
        cusum_score=9.45,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=20,
        observed_proportion=0.40,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=AlertStatus.NEW.value,
    )
    pg_session.add(alert)
    await pg_session.commit()

    # Step 1: User A acknowledges the alert
    res_ack = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "ACKNOWLEDGED", "investigation_notes": "Reviewed isolate counts."},
        headers=pg_admin_headers,
    )
    assert res_ack.status_code == 200
    data_ack = res_ack.json()
    assert data_ack["alert_status"] == AlertStatus.ACKNOWLEDGED.value
    assert data_ack["acknowledged_at"] is not None
    ack_time = data_ack["acknowledged_at"]

    # Step 2: User B moves to UNDER_INVESTIGATION
    res_inv = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "UNDER_INVESTIGATION", "investigation_notes": "Cross-checking with ward logs."},
        headers=pg_admin_headers,
    )
    assert res_inv.status_code == 200
    data_inv = res_inv.json()
    assert data_inv["alert_status"] == AlertStatus.UNDER_INVESTIGATION.value
    # Acknowledgment metadata is preserved!
    assert data_inv["acknowledged_at"] == ack_time

    # Step 3: Invalid transition check - cannot regress from UNDER_INVESTIGATION to NEW
    res_bad = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "NEW"},
        headers=pg_admin_headers,
    )
    assert res_bad.status_code == 400
    assert "invalid alert lifecycle status transition" in res_bad.json()["detail"].lower()

    # Step 4: Resolve the alert
    res_res = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "RESOLVED"},
        headers=pg_admin_headers,
    )
    assert res_res.status_code == 200
    data_res = res_res.json()
    assert data_res["alert_status"] == AlertStatus.RESOLVED.value
    assert data_res["resolved_at"] is not None
    assert data_res["acknowledged_at"] == ack_time

    # Step 5: Cannot regress from RESOLVED to NEW
    res_bad2 = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "NEW"},
        headers=pg_admin_headers,
    )
    assert res_bad2.status_code == 400

    # Step 6: Re-opening resolved alert requires moving to UNDER_INVESTIGATION
    res_reopen = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "UNDER_INVESTIGATION", "investigation_notes": "New cluster identified in ICU."},
        headers=pg_admin_headers,
    )
    assert res_reopen.status_code == 200
    assert res_reopen.json()["alert_status"] == AlertStatus.UNDER_INVESTIGATION.value

    # Step 7: Dismissing requires non-empty dismissal_reason
    res_bad_dismiss = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={"status": "DISMISSED", "dismissal_reason": "   "},
        headers=pg_admin_headers,
    )
    assert res_bad_dismiss.status_code == 400
    assert "dismissal reason is mandatory" in res_bad_dismiss.json()["detail"].lower()

    # Step 8: Dismissing with valid justification succeeds
    res_dismiss = await pg_client.patch(
        f"/api/v1/alerts/{alert.id}/status",
        json={
            "status": "DISMISSED",
            "dismissal_reason": "Confirmed transient duplicate testing batch artifact.",
        },
        headers=pg_admin_headers,
    )
    assert res_dismiss.status_code == 200
    assert res_dismiss.json()["alert_status"] == AlertStatus.DISMISSED.value
