"""
tests/postgres/test_postgres_e2e_workflow.py
============================================
End-to-end full application workflow verification against live PostgreSQL 18.
Executes the complete AMR Sentinel surveillance pipeline through HTTP API requests:
1. Authentication (POST /api/v1/auth/login)
2. Laboratory discovery (GET /api/v1/laboratories/{id})
3. CSV file upload (POST /api/v1/ast/observations/upload)
4. Ingestion job inspection (GET /api/v1/ast/ingestion-jobs/{id})
5. Verification of accepted/rejected observation counts
6. Monthly surveillance aggregation (POST /api/v1/ast/aggregates/compute)
7. Querying monthly aggregates (GET /api/v1/ast/aggregates)
8. Historical baseline assessment (POST /api/v1/baselines/assess)
9. Baseline qualification verification (ACCEPTED / Wilson Score intervals)
10. Epidemiological review override execution (POST /api/v1/baselines/{id}/override)
11. Prospective monitoring dataset ingestion & aggregation
12. Sequential CUSUM monitoring execution (POST /api/v1/detection/execute)
13. Detection run retrieval (GET /api/v1/detection/runs/{run_id})
14. Early-warning alerts retrieval (GET /api/v1/alerts)
15. Alert evidence accumulation statistics verification (S_t >= h=8.0)
16. Alert acknowledgment (PATCH /api/v1/alerts/{id}/status -> ACKNOWLEDGED)
17. Alert epidemiological investigation (PATCH /api/v1/alerts/{id}/status -> UNDER_INVESTIGATION)
18. Alert resolution & dismissal (PATCH /api/v1/alerts/{id}/status -> RESOLVED / DISMISSED)
19. Final PostgreSQL persistence & consistency verification
"""

import io
import uuid
import pytest
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import ASTIngestionJob, ASTObservation, MonthlyASTAggregate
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

pytestmark = pytest.mark.postgres


def build_synthetic_ast_csv(
    organism_name: str,
    antibiotic_name: str,
    months: list,
    isolates_per_month: int = 50,
    resistance_rate: float = 0.10,
) -> str:
    """
    Generate synthetic CSV content for AST observations.
    Separates MIC (mg/L) and disk diffusion (mm) measurements cleanly.
    """
    lines = [
        "organism,antibiotic,collection_date,raw_phenotype,mic_value_mg_l,disk_zone_diameter_mm,isolate_id"
    ]
    for ym in months:
        n_res = int(round(isolates_per_month * resistance_rate))
        for i in range(isolates_per_month):
            iso_id = f"ISO_{ym}_{i:03d}"
            day = min(i + 1, 28)
            date_str = f"{ym}-{day:02d}"
            if i < n_res:
                pheno = "RESISTANT"
                mic = "16.0"
                disk = ""
            else:
                pheno = "SUSCEPTIBLE"
                mic = ""
                disk = "24.0"
            lines.append(
                f"{organism_name},{antibiotic_name},{date_str},{pheno},{mic},{disk},{iso_id}"
            )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Complete End-to-End Surveillance Workflow
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_complete_e2e_surveillance_workflow(
    pg_client: httpx.AsyncClient,
    pg_session: AsyncSession,
    pg_organization: Organization,
    pg_laboratory: Laboratory,
    pg_director: User,
    pg_organism: Organism,
    pg_antibiotic: Antibiotic,
):
    """
    Execute and verify the full 19-step end-to-end AMR Sentinel surveillance workflow
    against actual PostgreSQL storage using HTTP API calls.
    """
    # -----------------------------------------------------------------------
    # Step 1: Authenticate via POST /api/v1/auth/login
    # -----------------------------------------------------------------------
    login_payload = {
        "email": pg_director.email,
        "password": "directorpass123",
    }
    login_res = await pg_client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token_data = login_res.json()
    assert "access_token" in token_data
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # -----------------------------------------------------------------------
    # Step 2: Retrieve Laboratory details via GET /api/v1/laboratories/{id}
    # -----------------------------------------------------------------------
    lab_res = await pg_client.get(f"/api/v1/laboratories/{pg_laboratory.id}", headers=headers)
    assert lab_res.status_code == 200
    assert lab_res.json()["lab_code"] == pg_laboratory.lab_code

    # -----------------------------------------------------------------------
    # Step 3: Upload 12-Month Calibration AST CSV (2023-01 to 2023-12)
    # -----------------------------------------------------------------------
    calib_months = [f"2023-{m:02d}" for m in range(1, 13)]
    calib_csv = build_synthetic_ast_csv(
        organism_name=pg_organism.scientific_name,
        antibiotic_name=pg_antibiotic.name,
        months=calib_months,
        isolates_per_month=50,
        resistance_rate=0.10,  # Stable 10% resistance
    )
    # 12 months * 50 isolates = 600 observations

    upload_files = {
        "file": ("calib_2023.csv", calib_csv.encode("utf-8"), "text/csv"),
    }
    upload_data = {
        "laboratory_id": str(pg_laboratory.id),
    }
    upload_res = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files=upload_files,
        data=upload_data,
        headers=headers,
    )
    assert upload_res.status_code == 201, f"Upload failed: {upload_res.text}"
    job_info = upload_res.json()
    job_id = job_info["id"]

    # -----------------------------------------------------------------------
    # Step 4 & 5: Retrieve Ingestion Job & Verify Counts
    # -----------------------------------------------------------------------
    job_res = await pg_client.get(f"/api/v1/ast/ingestion-jobs/{job_id}", headers=headers)
    assert job_res.status_code == 200
    job_details = job_res.json()
    assert job_details["status"] == "COMPLETED"
    assert job_details["total_rows"] == 600
    assert job_details["accepted_rows"] == 600
    assert job_details["rejected_rows"] == 0

    # PostgreSQL Consistency Check 1: observations count
    obs_count_stmt = select(ASTObservation).where(ASTObservation.ingestion_job_id == uuid.UUID(job_id))
    obs_count_res = await pg_session.execute(obs_count_stmt)
    assert len(obs_count_res.scalars().all()) == 600

    # -----------------------------------------------------------------------
    # Step 6: Generate Monthly Aggregates via POST /api/v1/ast/aggregates/compute
    # -----------------------------------------------------------------------
    agg_payload = {
        "laboratory_id": str(pg_laboratory.id),
        "organism_id": str(pg_organism.id),
        "antibiotic_id": str(pg_antibiotic.id),
    }
    agg_res = await pg_client.post("/api/v1/ast/aggregates/compute", json=agg_payload, headers=headers)
    assert agg_res.status_code == 200
    aggs = agg_res.json()
    assert len(aggs) == 12

    # -----------------------------------------------------------------------
    # Step 7: Query Monthly Aggregates via GET /api/v1/ast/aggregates
    # -----------------------------------------------------------------------
    list_agg_res = await pg_client.get(
        "/api/v1/ast/aggregates",
        params={
            "laboratory_id": str(pg_laboratory.id),
            "organism_id": str(pg_organism.id),
            "antibiotic_id": str(pg_antibiotic.id),
        },
        headers=headers,
    )
    assert list_agg_res.status_code == 200
    queried_aggs = list_agg_res.json()
    assert len(queried_aggs) == 12
    # Verify values for first month (50 tested, 5 resistant, prop = 0.10)
    assert queried_aggs[0]["n_tested"] == 50
    assert queried_aggs[0]["n_resistant"] == 5
    assert queried_aggs[0]["raw_resistance_proportion"] == 0.10

    # -----------------------------------------------------------------------
    # Step 8 & 9: Assess 12-Month Baseline & Verify ACCEPTED Qualification
    # -----------------------------------------------------------------------
    assess_payload = {
        "laboratory_id": str(pg_laboratory.id),
        "organism_id": str(pg_organism.id),
        "antibiotic_id": str(pg_antibiotic.id),
        "calibration_start_month": "2023-01",
    }
    assess_res = await pg_client.post("/api/v1/baselines/assess", json=assess_payload, headers=headers)
    assert assess_res.status_code == 201, f"Baseline assessment failed: {assess_res.text}"
    baseline_data = assess_res.json()
    baseline_id = baseline_data["id"]

    assert baseline_data["integrity_status"] == "ACCEPTED"
    assert baseline_data["valid_observations_count"] == 12
    assert baseline_data["total_tested"] == 600
    assert baseline_data["total_resistant"] == 60
    assert baseline_data["baseline_probability"] == 0.10
    assert baseline_data["ci_lower_95"] is not None
    assert baseline_data["ci_upper_95"] is not None
    assert baseline_data["trend_detected"] is False
    assert baseline_data["changepoint_detected"] is False

    # -----------------------------------------------------------------------
    # Step 10: Exercise REVIEW Approval on a trend-flagged baseline
    # -----------------------------------------------------------------------
    # Seed a second target antibiotic with strong upward trend (10% -> 60%)
    abx_trend = Antibiotic(
        id=uuid.uuid4(),
        name=f"Cefotaxime PG {uuid.uuid4().hex[:6]}",
        code=f"CTX_{uuid.uuid4().hex[:4]}",
        drug_class="Cephalosporins",
    )
    pg_session.add(abx_trend)
    await pg_session.flush()

    for m in range(1, 13):
        # Resistance ramps up from 5 to 30 out of 50
        n_res_trend = int(round(5 + (m * 2.1)))
        agg_tr = MonthlyASTAggregate(
            id=uuid.uuid4(),
            laboratory_id=pg_laboratory.id,
            organism_id=pg_organism.id,
            antibiotic_id=abx_trend.id,
            year_month=f"2023-{m:02d}",
            month_index=2023 * 12 + m,
            n_tested=50,
            n_resistant=n_res_trend,
            n_intermediate=0,
            n_susceptible=50 - n_res_trend,
            n_not_defined=0,
            n_excluded=0,
            raw_resistance_proportion=round(n_res_trend / 50, 5),
            is_sparse_month=False,
            is_missing_month=False,
        )
        pg_session.add(agg_tr)
    await pg_session.flush()

    # Assess baseline for trending stream
    assess_trend_res = await pg_client.post(
        "/api/v1/baselines/assess",
        json={
            "laboratory_id": str(pg_laboratory.id),
            "organism_id": str(pg_organism.id),
            "antibiotic_id": str(abx_trend.id),
            "calibration_start_month": "2023-01",
        },
        headers=headers,
    )
    assert assess_trend_res.status_code == 201
    trend_baseline_id = assess_trend_res.json()["id"]
    assert assess_trend_res.json()["integrity_status"] == "REVIEW"

    # Approve override as LAB_DIRECTOR
    override_res = await pg_client.post(
        f"/api/v1/baselines/{trend_baseline_id}/override",
        json={
            "justification": "Epidemiological committee reviewed upward trend and confirmed testing shift.",
            "is_research_override": True,
        },
        headers=headers,
    )
    assert override_res.status_code == 200
    assert override_res.json()["is_override_approved"] is True
    assert override_res.json()["override_approved_by_user_id"] == str(pg_director.id)

    # -----------------------------------------------------------------------
    # Step 11: Upload Controlled Prospective Monitoring Dataset (2024-01 to 2024-08)
    # -----------------------------------------------------------------------
    # 8 months at 40% resistance (sharp increase over 10% baseline)
    mon_months = [f"2024-{m:02d}" for m in range(1, 9)]
    mon_csv = build_synthetic_ast_csv(
        organism_name=pg_organism.scientific_name,
        antibiotic_name=pg_antibiotic.name,
        months=mon_months,
        isolates_per_month=50,
        resistance_rate=0.40,  # 40% resistance
    )
    mon_upload_res = await pg_client.post(
        "/api/v1/ast/observations/upload",
        files={"file": ("mon_2024.csv", mon_csv.encode("utf-8"), "text/csv")},
        data={"laboratory_id": str(pg_laboratory.id)},
        headers=headers,
    )
    assert mon_upload_res.status_code == 201

    # Re-compute monthly aggregates to include 2024
    await pg_client.post("/api/v1/ast/aggregates/compute", json=agg_payload, headers=headers)

    # -----------------------------------------------------------------------
    # Step 12 & 13: Execute CUSUM Monitoring & Retrieve Detection Run
    # -----------------------------------------------------------------------
    detect_payload = {
        "baseline_assessment_id": baseline_id,
        "delta": 0.10,
        "h": 8.0,
    }
    detect_res = await pg_client.post("/api/v1/detection/execute", json=detect_payload, headers=headers)
    assert detect_res.status_code == 201, f"Detection failed: {detect_res.text}"
    run_data = detect_res.json()
    run_id = run_data["id"]

    assert run_data["run_status"] == "COMPLETED"
    assert run_data["scored_months_count"] == 8
    assert run_data["detector_name"] == "BinomialLikelihoodRatioCUSUM"
    assert run_data["total_alerts_count"] >= 1

    # Retrieve detection run by ID
    get_run_res = await pg_client.get(f"/api/v1/detection/runs/{run_id}", headers=headers)
    assert get_run_res.status_code == 200
    assert get_run_res.json()["id"] == run_id

    # -----------------------------------------------------------------------
    # Step 14 & 15: Retrieve Alerts & Verify Statistics
    # -----------------------------------------------------------------------
    alerts_res = await pg_client.get(
        "/api/v1/alerts",
        params={"laboratory_id": str(pg_laboratory.id)},
        headers=headers,
    )
    assert alerts_res.status_code == 200
    alerts_list = alerts_res.json()
    assert len(alerts_list) >= 1

    first_alert = alerts_list[0]
    first_alert_id = first_alert["id"]
    assert first_alert["cusum_score"] >= 8.0
    assert first_alert["decision_threshold"] == 8.0
    assert first_alert["delta_parameter"] == 0.10
    assert first_alert["alert_status"] == "NEW"

    # -----------------------------------------------------------------------
    # Step 16: Acknowledge an Alert (NEW -> ACKNOWLEDGED)
    # -----------------------------------------------------------------------
    ack_res = await pg_client.patch(
        f"/api/v1/alerts/{first_alert_id}/status",
        json={"status": "ACKNOWLEDGED"},
        headers=headers,
    )
    assert ack_res.status_code == 200
    assert ack_res.json()["alert_status"] == "ACKNOWLEDGED"
    assert ack_res.json()["acknowledged_by_user_id"] == str(pg_director.id)
    assert ack_res.json()["acknowledged_at"] is not None

    # -----------------------------------------------------------------------
    # Step 17: Move to Investigation (ACKNOWLEDGED -> UNDER_INVESTIGATION)
    # -----------------------------------------------------------------------
    inv_res = await pg_client.patch(
        f"/api/v1/alerts/{first_alert_id}/status",
        json={
            "status": "UNDER_INVESTIGATION",
            "investigation_notes": "Cross-checking microbiology culture work cards for repeat patient swabs.",
        },
        headers=headers,
    )
    assert inv_res.status_code == 200
    assert inv_res.json()["alert_status"] == "UNDER_INVESTIGATION"
    assert "repeat patient swabs" in inv_res.json()["investigation_notes"]

    # -----------------------------------------------------------------------
    # Step 18: Resolve Alert (UNDER_INVESTIGATION -> RESOLVED)
    # -----------------------------------------------------------------------
    res_res = await pg_client.patch(
        f"/api/v1/alerts/{first_alert_id}/status",
        json={"status": "RESOLVED"},
        headers=headers,
    )
    assert res_res.status_code == 200
    assert res_res.json()["alert_status"] == "RESOLVED"
    assert res_res.json()["resolved_by_user_id"] == str(pg_director.id)
    assert res_res.json()["resolved_at"] is not None

    # -----------------------------------------------------------------------
    # Step 19: Final PostgreSQL Persistence & Consistency Verification
    # -----------------------------------------------------------------------
    # Direct database verification on the active PostgreSQL session
    final_alert = await pg_session.get(SurveillanceAlert, uuid.UUID(first_alert_id))
    assert final_alert is not None
    assert final_alert.alert_status == AlertStatus.RESOLVED.value
    assert final_alert.resolved_by_user_id == pg_director.id
    assert final_alert.detection_run_id == uuid.UUID(run_id)
    assert final_alert.laboratory_id == pg_laboratory.id

    final_run = await pg_session.get(DetectionRun, uuid.UUID(run_id))
    assert final_run is not None
    assert final_run.baseline_assessment_id == uuid.UUID(baseline_id)
    assert final_run.scored_months_count == 8
    assert final_run.total_alerts_count == len(alerts_list)

    final_baseline = await pg_session.get(BaselineAssessment, uuid.UUID(baseline_id))
    assert final_baseline is not None
    assert final_baseline.integrity_status == "ACCEPTED"
    assert final_baseline.total_tested == 600

