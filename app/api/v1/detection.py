"""
app/api/v1/detection.py
=======================
Endpoints for prospective CUSUM surveillance detection execution and audit inspection.
"""

from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.laboratories import verify_laboratory_access
from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.surveillance import BaselineAssessment, DetectionRun
from app.models.user import User
from app.schemas.surveillance import DetectionRunRequest, DetectionRunResponse
from app.services.surveillance_monitoring_service import SurveillanceMonitoringService

router = APIRouter()


@router.post(
    "/execute",
    response_model=DetectionRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute Sequential CUSUM Surveillance Run",
)
async def execute_detection_run(
    payload: DetectionRunRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DetectionRun:
    """
    Execute prospective sequential binomial CUSUM detection against a qualified baseline.
    Generates alarms for decision threshold exceedance (S_t >= h).
    """
    b_stmt = select(BaselineAssessment).where(BaselineAssessment.id == payload.baseline_assessment_id)
    b_res = await db.execute(b_stmt)
    baseline = b_res.scalar_one_or_none()

    if not baseline:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Baseline assessment not found.",
        )

    await verify_laboratory_access(baseline.laboratory_id, current_user, db)

    detection_run = await SurveillanceMonitoringService.execute_monitoring_run(
        db=db,
        baseline_assessment_id=payload.baseline_assessment_id,
        monitoring_start_month=payload.monitoring_start_month,
        monitoring_end_month=payload.monitoring_end_month,
        delta=payload.delta,
        h=payload.h,
        executed_by_user=current_user,
    )
    return detection_run


@router.get(
    "/runs",
    response_model=List[DetectionRunResponse],
    summary="List Detection Runs",
)
async def list_detection_runs(
    laboratory_id: uuid.UUID = Query(...),
    organism_id: Optional[uuid.UUID] = Query(default=None),
    antibiotic_id: Optional[uuid.UUID] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[DetectionRun]:
    """Retrieve audit history of surveillance detection runs for a facility."""
    await verify_laboratory_access(laboratory_id, current_user, db)

    stmt = (
        select(DetectionRun)
        .options(
            selectinload(DetectionRun.laboratory),
            selectinload(DetectionRun.organism),
            selectinload(DetectionRun.antibiotic),
        )
        .where(DetectionRun.laboratory_id == laboratory_id)
    )

    if organism_id:
        stmt = stmt.where(DetectionRun.organism_id == organism_id)
    if antibiotic_id:
        stmt = stmt.where(DetectionRun.antibiotic_id == antibiotic_id)

    stmt = stmt.order_by(DetectionRun.executed_at.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/runs/{run_id}",
    response_model=DetectionRunResponse,
    summary="Get Detection Run Details",
)
async def get_detection_run(
    run_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DetectionRun:
    """Retrieve full audit metadata for a specific surveillance detection run."""
    stmt = (
        select(DetectionRun)
        .options(
            selectinload(DetectionRun.laboratory),
            selectinload(DetectionRun.organism),
            selectinload(DetectionRun.antibiotic),
            selectinload(DetectionRun.baseline_assessment),
            selectinload(DetectionRun.alerts),
        )
        .where(DetectionRun.id == run_id)
    )
    result = await db.execute(stmt)
    run = result.scalar_one_or_none()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Detection run not found.",
        )

    await verify_laboratory_access(run.laboratory_id, current_user, db)
    return run

