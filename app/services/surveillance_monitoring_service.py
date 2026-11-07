"""
app/services/surveillance_monitoring_service.py
===============================================
Service integrating the research CUSUMDetector with database aggregates.
Executes prospective binomial likelihood-ratio CUSUM change detection,
preserves missing-month semantics, and persists surveillance alarms.
"""

import hashlib
from datetime import datetime, timezone
from typing import Dict, List, Optional
import uuid
from fastapi import HTTPException, status
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ast import MonthlyASTAggregate
from app.models.surveillance import (
    AlertStatus,
    BaselineAssessment,
    BaselineEligibilityStatus,
    DetectionRun,
    SurveillanceAlert,
)
from app.models.user import User
from src.baseline_estimator import BaselineResult, BaselineStatus, WilsonScoreInterval
from src.detector_cusum import CUSUMDetector, CUSUMDetectorConfig


class SurveillanceMonitoringService:
    """Orchestrates Phase II sequential CUSUM surveillance monitoring."""

    @classmethod
    async def execute_monitoring_run(
        cls,
        db: AsyncSession,
        baseline_assessment_id: uuid.UUID,
        monitoring_start_month: Optional[str] = None,
        monitoring_end_month: Optional[str] = None,
        delta: float = 0.10,
        h: float = 8.0,
        executed_by_user: Optional[User] = None,
    ) -> DetectionRun:
        """
        Execute prospective binomial CUSUM detection against a validated baseline.
        Enforces baseline eligibility gating, missing-month semantics, and threshold alarms.
        """
        # 1. Load baseline assessment
        stmt = (
            select(BaselineAssessment)
            .options(
                selectinload(BaselineAssessment.laboratory),
                selectinload(BaselineAssessment.organism),
                selectinload(BaselineAssessment.antibiotic),
            )
            .where(BaselineAssessment.id == baseline_assessment_id)
        )
        result = await db.execute(stmt)
        baseline = result.scalar_one_or_none()

        if not baseline:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Baseline assessment not found.",
            )

        # 2. Strict baseline eligibility gating check
        if baseline.integrity_status == BaselineEligibilityStatus.REJECTED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="REJECTED baselines are prohibited from surveillance monitoring due to historical integrity failure.",
            )

        if (
            baseline.integrity_status == BaselineEligibilityStatus.REVIEW.value
            and not baseline.is_override_approved
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="REVIEW baseline requires an approved epidemiological review override before prospective monitoring can execute.",
            )

        # 3. Retrieve chronological prospective monthly aggregates
        # Must be strictly after the calibration window
        calib_end = baseline.calibration_end_month
        agg_stmt = (
            select(MonthlyASTAggregate)
            .where(
                MonthlyASTAggregate.laboratory_id == baseline.laboratory_id,
                MonthlyASTAggregate.organism_id == baseline.organism_id,
                MonthlyASTAggregate.antibiotic_id == baseline.antibiotic_id,
                MonthlyASTAggregate.year_month > calib_end,
            )
            .order_by(MonthlyASTAggregate.year_month.asc())
        )
        agg_result = await db.execute(agg_stmt)
        prospective_aggs = agg_result.scalars().all()

        if monitoring_start_month:
            prospective_aggs = [a for a in prospective_aggs if a.year_month >= monitoring_start_month]
        if monitoring_end_month:
            prospective_aggs = [a for a in prospective_aggs if a.year_month <= monitoring_end_month]

        if not prospective_aggs:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No prospective monthly aggregates found for monitoring after calibration window ({calib_end}).",
            )

        actual_mon_start = prospective_aggs[0].year_month
        actual_mon_end = prospective_aggs[-1].year_month

        # Compute deterministic logical execution key for idempotency
        key_raw = f"{baseline.laboratory_id}:{baseline.organism_id}:{baseline.antibiotic_id}:{baseline.id}:{actual_mon_start}:{actual_mon_end}:{delta:.4f}:{h:.4f}"
        execution_key = hashlib.sha256(key_raw.encode("utf-8")).hexdigest()

        # Idempotent execution check: return existing completed run if identical request
        existing_run_stmt = (
            select(DetectionRun)
            .options(
                selectinload(DetectionRun.laboratory),
                selectinload(DetectionRun.organism),
                selectinload(DetectionRun.antibiotic),
                selectinload(DetectionRun.baseline_assessment),
                selectinload(DetectionRun.alerts),
            )
            .where(
                DetectionRun.execution_key == execution_key,
                DetectionRun.run_status == "COMPLETED",
            )
            .order_by(DetectionRun.executed_at.desc())
        )
        existing_run_res = await db.execute(existing_run_stmt)
        existing_run = existing_run_res.scalars().first()
        if existing_run:
            return existing_run

        # 4. Construct input DataFrame for CUSUMDetector
        # Months 0..11 are calibration dummy indices (or dummy calibration rows)
        # Months 12..12+N are prospective monitoring rows
        lab_id_str = str(baseline.laboratory_id)
        records = []

        # Dummy calibration rows to satisfy detector format
        for m_idx in range(12):
            records.append({
                "lab_id": lab_id_str,
                "month": m_idx,
                "n_tested": 10,
                "n_resistant": int(round(10 * (baseline.baseline_probability or 0.10))),
            })

        # Prospective monitoring rows
        for offset, agg in enumerate(prospective_aggs):
            m_idx = 12 + offset
            if agg.is_missing_month or agg.n_tested == 0:
                records.append({
                    "lab_id": lab_id_str,
                    "month": m_idx,
                    "n_tested": 0,
                    "n_resistant": 0,
                })
            else:
                records.append({
                    "lab_id": lab_id_str,
                    "month": m_idx,
                    "n_tested": agg.n_tested,
                    "n_resistant": agg.n_resistant,
                })

        obs_df = pd.DataFrame(records)

        # 5. Instantiate research CUSUMDetector with frozen parameters
        detector_config = CUSUMDetectorConfig(
            calibration_months=12,
            delta=delta,
            h=h,
            strict_baseline_mode=True,
            allow_review_override=baseline.is_override_approved,
        )
        detector = CUSUMDetector(config=detector_config)

        # Build external_baselines dictionary mapping lab_id -> BaselineResult
        mock_baseline_result = BaselineResult(
            laboratory_id=lab_id_str,
            baseline_probability=baseline.baseline_probability,
            confidence_interval=WilsonScoreInterval(
                proportion=baseline.baseline_probability or 0.1,
                ci_lower=baseline.ci_lower_95 or 0.05,
                ci_upper=baseline.ci_upper_95 or 0.15,
                confidence_level=0.95,
                total_tested=baseline.total_tested,
                total_resistant=baseline.total_resistant,
            ),
            calibration_start_month=0,
            calibration_end_month=12,
            expected_observations=12,
            valid_observations=baseline.valid_observations_count,
            missing_observations=baseline.missing_observations_count,
            total_tested=baseline.total_tested,
            total_resistant=baseline.total_resistant,
            integrity_status=BaselineStatus(baseline.integrity_status),
            is_usable_for_monitoring=(baseline.integrity_status == "ACCEPTED" or baseline.is_override_approved),
        )

        external_baselines = {lab_id_str: mock_baseline_result}

        # 6. Execute detection
        scored_df = detector.detect(obs_df, external_baselines=external_baselines)

        # 7. Extract scored prospective rows (month >= 12)
        scored_monitoring = scored_df[scored_df["month"] >= 12].reset_index(drop=True)

        # 8. Create DetectionRun entity
        detection_run = DetectionRun(
            id=uuid.uuid4(),
            laboratory_id=baseline.laboratory_id,
            organism_id=baseline.organism_id,
            antibiotic_id=baseline.antibiotic_id,
            baseline_assessment_id=baseline.id,
            monitoring_start_month=actual_mon_start,
            monitoring_end_month=actual_mon_end,
            execution_key=execution_key,
            detector_name="BinomialLikelihoodRatioCUSUM",
            delta_parameter=delta,
            h_threshold_parameter=h,
            scored_months_count=len(scored_monitoring),
            total_alerts_count=0,
            run_status="COMPLETED",
            executed_by_user_id=executed_by_user.id if executed_by_user else None,
            executed_at=datetime.now(timezone.utc),
        )
        db.add(detection_run)
        await db.flush()

        # 9. Persist alerts for rows where alert is True (deduplicating identical signals)
        total_alerts = 0
        for i, row in scored_monitoring.iterrows():
            agg_record = prospective_aggs[i]
            if bool(row.get("alert", False)):
                total_alerts += 1

                # Check if alert already exists for this stream and month to prevent duplicate alarms
                exist_alert_stmt = select(SurveillanceAlert).where(
                    SurveillanceAlert.laboratory_id == baseline.laboratory_id,
                    SurveillanceAlert.organism_id == baseline.organism_id,
                    SurveillanceAlert.antibiotic_id == baseline.antibiotic_id,
                    SurveillanceAlert.alert_month == agg_record.year_month,
                )
                exist_alert_res = await db.execute(exist_alert_stmt)
                existing_alert = exist_alert_res.scalars().first()

                if not existing_alert:
                    alert = SurveillanceAlert(
                        id=uuid.uuid4(),
                        detection_run_id=detection_run.id,
                        laboratory_id=baseline.laboratory_id,
                        organism_id=baseline.organism_id,
                        antibiotic_id=baseline.antibiotic_id,
                        alert_month=agg_record.year_month,
                        month_index=int(row["month"]),
                        cusum_score=float(row["cusum_score"]),
                        decision_threshold=h,
                        observed_n_tested=int(row["n_tested"]),
                        observed_n_resistant=int(row["n_resistant"]),
                        observed_proportion=float(row["observed_proportion"]),
                        baseline_probability=float(row["p0_baseline"]),
                        delta_parameter=delta,
                        alert_status=AlertStatus.NEW.value,
                    )
                    db.add(alert)

        detection_run.total_alerts_count = total_alerts
        await db.commit()

        # Eagerly load run
        stmt_refresh = (
            select(DetectionRun)
            .options(
                selectinload(DetectionRun.laboratory),
                selectinload(DetectionRun.organism),
                selectinload(DetectionRun.antibiotic),
                selectinload(DetectionRun.baseline_assessment),
                selectinload(DetectionRun.alerts),
            )
            .where(DetectionRun.id == detection_run.id)
        )
        res_ref = await db.execute(stmt_refresh)
        return res_ref.scalar_one()

