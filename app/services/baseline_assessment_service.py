"""
app/services/baseline_assessment_service.py
===========================================
Service integrating the research BaselineIntegrityEngine with database aggregates.
Computes Phase I baseline integrity assessments, enforces Wilson score intervals,
screening criteria, and manages auditable review overrides.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
import uuid
from fastapi import HTTPException, status
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ast import MonthlyASTAggregate
from app.models.laboratory import Laboratory
from app.models.reference import Antibiotic, Organism
from app.models.surveillance import (
    BaselineAssessment,
    BaselineEligibilityStatus,
)
from app.models.user import User, UserRole
from src.baseline_integrity import BaselineIntegrityConfig, BaselineIntegrityEngine


def generate_month_sequence(start_year_month: str, count: int) -> List[str]:
    """Generate sequential list of YYYY-MM strings of length count."""
    y, m = map(int, start_year_month.split("-"))
    months = []
    for _ in range(count):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


class BaselineAssessmentService:
    """Orchestrates historical baseline integrity assessment via src/baseline_integrity.py."""

    @classmethod
    async def assess_stream(
        cls,
        db: AsyncSession,
        laboratory_id: uuid.UUID,
        organism_id: uuid.UUID,
        antibiotic_id: uuid.UUID,
        calibration_start_month: Optional[str] = None,
        config: Optional[BaselineIntegrityConfig] = None,
        force_reassess: bool = False,
    ) -> BaselineAssessment:
        """
        Evaluate historical 12-month calibration aggregates using BaselineIntegrityEngine.
        Persists outcome (ACCEPTED, REVIEW, REJECTED) and supporting statistical test details.
        Supports idempotency to preserve existing review overrides and prevent redundant runs.
        """
        if config is None:
            # Frozen research configuration matching Milestone 5.1/6
            config = BaselineIntegrityConfig(
                calibration_months=12,
                min_valid_observations=6,
                min_coverage_pct=75.0,
                min_total_tested=100,
                trend_alpha=0.05,
                changepoint_alpha=0.05,
            )

        # 1. Query existing monthly aggregates for stream
        stmt = (
            select(MonthlyASTAggregate)
            .where(
                MonthlyASTAggregate.laboratory_id == laboratory_id,
                MonthlyASTAggregate.organism_id == organism_id,
                MonthlyASTAggregate.antibiotic_id == antibiotic_id,
            )
            .order_by(MonthlyASTAggregate.year_month.asc())
        )
        result = await db.execute(stmt)
        aggregates = result.scalars().all()

        if not aggregates and not calibration_start_month:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No monthly aggregates found for this laboratory-organism-antibiotic stream.",
            )

        # Determine start month
        start_month = calibration_start_month
        if not start_month:
            start_month = aggregates[0].year_month

        # Generate the 12 expected calendar months
        window_months = generate_month_sequence(start_month, config.calibration_months)
        end_month = window_months[-1]

        # Idempotency check: if not forcing reassessment, return existing assessment if present
        if not force_reassess:
            exist_stmt = (
                select(BaselineAssessment)
                .options(
                    selectinload(BaselineAssessment.laboratory),
                    selectinload(BaselineAssessment.organism),
                    selectinload(BaselineAssessment.antibiotic),
                )
                .where(
                    BaselineAssessment.laboratory_id == laboratory_id,
                    BaselineAssessment.organism_id == organism_id,
                    BaselineAssessment.antibiotic_id == antibiotic_id,
                    BaselineAssessment.calibration_start_month == start_month,
                    BaselineAssessment.calibration_end_month == end_month,
                )
                .order_by(BaselineAssessment.created_at.desc())
            )
            exist_res = await db.execute(exist_stmt)
            existing_assessment = exist_res.scalars().first()
            if existing_assessment:
                return existing_assessment

        # Map existing aggregates by year_month
        agg_map = {a.year_month: a for a in aggregates}

        # 2. Build DataFrame expected by src/baseline_integrity.py
        # Strict columns: lab_id, month, n_tested, n_resistant
        records = []
        lab_id_str = str(laboratory_id)
        for idx, ym in enumerate(window_months):
            if ym in agg_map:
                agg = agg_map[ym]
                if agg.is_missing_month or agg.n_tested == 0:
                    records.append({
                        "lab_id": lab_id_str,
                        "month": idx,
                        "n_tested": np.nan,
                        "n_resistant": np.nan,
                    })
                else:
                    records.append({
                        "lab_id": lab_id_str,
                        "month": idx,
                        "n_tested": agg.n_tested,
                        "n_resistant": agg.n_resistant,
                    })
            else:
                # Calendar month entirely unobserved in database
                records.append({
                    "lab_id": lab_id_str,
                    "month": idx,
                    "n_tested": np.nan,
                    "n_resistant": np.nan,
                })

        calib_df = pd.DataFrame(records)

        # 3. Invoke frozen BaselineIntegrityEngine
        # Signature: evaluate_laboratory(lab_id: str, lab_obs: pd.DataFrame)
        engine = BaselineIntegrityEngine(config=config)
        baseline_res = engine.evaluate_laboratory(lab_id_str, calib_df)

        # 4. Extract statistical test outcomes
        ci_lower = None
        ci_upper = None
        if baseline_res.confidence_interval:
            ci_lower = baseline_res.confidence_interval.ci_lower
            ci_upper = baseline_res.confidence_interval.ci_upper

        trend_detected = False
        trend_p = None
        trend_details = None
        if baseline_res.trend_assessment:
            trend_detected = bool(baseline_res.trend_assessment.get("trend_detected", False))
            trend_p = baseline_res.trend_assessment.get("p_value")
            trend_details = baseline_res.trend_assessment

        cp_detected = False
        cp_p = None
        cp_details = None
        if baseline_res.change_point_assessment:
            cp_detected = bool(baseline_res.change_point_assessment.get("change_point_detected", False))
            cp_p = baseline_res.change_point_assessment.get("p_value")
            cp_details = baseline_res.change_point_assessment

        # 5. Persist BaselineAssessment entity
        assessment = BaselineAssessment(
            id=uuid.uuid4(),
            laboratory_id=laboratory_id,
            organism_id=organism_id,
            antibiotic_id=antibiotic_id,
            calibration_start_month=start_month,
            calibration_end_month=end_month,
            calibration_months_count=config.calibration_months,
            valid_observations_count=baseline_res.valid_observations,
            missing_observations_count=baseline_res.missing_observations,
            total_tested=baseline_res.total_tested,
            total_resistant=baseline_res.total_resistant,
            baseline_probability=baseline_res.baseline_probability,
            ci_lower_95=ci_lower,
            ci_upper_95=ci_upper,
            integrity_status=baseline_res.integrity_status.value,
            assessment_reasons=baseline_res.assessment_reasons,
            explanation=baseline_res.explanation,
            trend_detected=trend_detected,
            trend_p_value=trend_p,
            changepoint_detected=cp_detected,
            changepoint_p_value=cp_p,
            trend_details=trend_details,
            changepoint_details=cp_details,
            is_override_approved=False,
            is_research_override=False,
            algorithm_version="1.0.0-binomial-cusum",
        )
        db.add(assessment)
        await db.commit()

        # Eagerly load relationships
        stmt_refresh = (
            select(BaselineAssessment)
            .options(
                selectinload(BaselineAssessment.laboratory),
                selectinload(BaselineAssessment.organism),
                selectinload(BaselineAssessment.antibiotic),
            )
            .where(BaselineAssessment.id == assessment.id)
        )
        res_ref = await db.execute(stmt_refresh)
        return res_ref.scalar_one()

    @classmethod
    async def override_review_baseline(
        cls,
        db: AsyncSession,
        assessment_id: uuid.UUID,
        approving_user: User,
        justification: str,
        is_research_override: bool = True,
    ) -> BaselineAssessment:
        """
        Execute an authorized epidemiological review override for a REVIEW baseline.
        Strict safeguards:
        - REJECTED baselines can NEVER be overridden.
        - ACCEPTED baselines do not need overrides.
        - Records user ID, timestamp, and justification for governance.
        """
        stmt = (
            select(BaselineAssessment)
            .options(
                selectinload(BaselineAssessment.laboratory),
                selectinload(BaselineAssessment.organism),
                selectinload(BaselineAssessment.antibiotic),
            )
            .where(BaselineAssessment.id == assessment_id)
        )
        result = await db.execute(stmt)
        assessment = result.scalar_one_or_none()

        if not assessment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Baseline assessment not found.",
            )

        if assessment.integrity_status == BaselineEligibilityStatus.REJECTED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="REJECTED baselines cannot be overridden under any circumstances. Historical integrity failure is structural.",
            )

        if assessment.integrity_status == BaselineEligibilityStatus.ACCEPTED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ACCEPTED baselines are already eligible for surveillance monitoring and do not require an override.",
            )

        # Enforce role permission
        if approving_user.role not in {
            UserRole.GLOBAL_ADMIN.value,
            UserRole.NETWORK_EPIDEMIOLOGIST.value,
            UserRole.LAB_DIRECTOR.value,
        }:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User role is not authorized to grant epidemiological review overrides.",
            )

        assessment.is_override_approved = True
        assessment.override_approved_by_user_id = approving_user.id
        assessment.override_justification = justification
        assessment.override_timestamp = datetime.now(timezone.utc)
        assessment.is_research_override = is_research_override

        await db.commit()
        await db.refresh(assessment)
        return assessment

