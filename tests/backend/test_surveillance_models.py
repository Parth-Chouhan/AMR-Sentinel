"""
tests/backend/test_surveillance_models.py
=========================================
Unit tests for surveillance data models: BaselineAssessment, DetectionRun,
and SurveillanceAlert.
"""

from datetime import datetime, timezone
import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.laboratory import Laboratory
from app.models.reference import Antibiotic, Organism
from app.models.surveillance import (
    AlertStatus,
    BaselineAssessment,
    BaselineEligibilityStatus,
    DetectionRun,
    SurveillanceAlert,
)


@pytest.mark.asyncio
async def test_baseline_assessment_model_creation(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify BaselineAssessment creation, Wilson score storage, and relations."""
    assessment = BaselineAssessment(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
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
    db_session.add(assessment)
    await db_session.commit()

    assert assessment.id is not None
    assert assessment.integrity_status == "ACCEPTED"
    assert assessment.baseline_probability == 0.10
    assert assessment.is_override_approved is False


@pytest.mark.asyncio
async def test_detection_run_and_alert_cascade(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify DetectionRun creation, alert generation, and cascade deletion."""
    assessment = BaselineAssessment(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        calibration_start_month="2023-01",
        calibration_end_month="2023-12",
        calibration_months_count=12,
        valid_observations_count=12,
        total_tested=600,
        total_resistant=60,
        baseline_probability=0.10,
        integrity_status=BaselineEligibilityStatus.ACCEPTED.value,
    )
    db_session.add(assessment)
    await db_session.commit()

    run = DetectionRun(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        baseline_assessment_id=assessment.id,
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
    db_session.add(run)
    await db_session.commit()

    alert = SurveillanceAlert(
        detection_run_id=run.id,
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        alert_month="2024-04",
        month_index=15,
        cusum_score=8.45,
        decision_threshold=8.0,
        observed_n_tested=50,
        observed_n_resistant=15,
        observed_proportion=0.30,
        baseline_probability=0.10,
        delta_parameter=0.10,
        alert_status=AlertStatus.NEW.value,
    )
    db_session.add(alert)
    await db_session.commit()

    assert alert.id is not None
    assert alert.cusum_score == 8.45

    # Delete run -> cascades to alert
    await db_session.delete(run)
    await db_session.commit()

    res = await db_session.get(SurveillanceAlert, alert.id)
    assert res is None

