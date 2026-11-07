"""
app/api/v1/baselines.py
=======================
Endpoints for baseline integrity assessment and auditable review overrides.
"""

from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.laboratories import verify_laboratory_access
from app.core.dependencies import get_current_user, require_role
from app.database import get_db
from app.models.surveillance import BaselineAssessment
from app.models.user import User, UserRole
from app.schemas.surveillance import (
    BaselineAssessmentRequest,
    BaselineAssessmentResponse,
    BaselineOverrideRequest,
)
from app.services.baseline_assessment_service import BaselineAssessmentService

router = APIRouter()


@router.post(
    "/assess",
    response_model=BaselineAssessmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Evaluate Historical Baseline Integrity",
)
async def assess_baseline(
    payload: BaselineAssessmentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BaselineAssessment:
    """
    Execute Phase I baseline integrity screening across historical monthly aggregates.
    Evaluates data sufficiency, coverage, logistic trend, and changepoints.
    """
    await verify_laboratory_access(payload.laboratory_id, current_user, db)

    assessment = await BaselineAssessmentService.assess_stream(
        db=db,
        laboratory_id=payload.laboratory_id,
        organism_id=payload.organism_id,
        antibiotic_id=payload.antibiotic_id,
        calibration_start_month=payload.calibration_start_month,
        force_reassess=payload.force_reassess,
    )
    return assessment


@router.get(
    "",
    response_model=List[BaselineAssessmentResponse],
    summary="List Baseline Assessments",
)
async def list_baselines(
    laboratory_id: uuid.UUID = Query(...),
    organism_id: Optional[uuid.UUID] = Query(default=None),
    antibiotic_id: Optional[uuid.UUID] = Query(default=None),
    integrity_status: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[BaselineAssessment]:
    """Retrieve historical baseline assessments for an authorized laboratory."""
    await verify_laboratory_access(laboratory_id, current_user, db)

    stmt = (
        select(BaselineAssessment)
        .options(
            selectinload(BaselineAssessment.laboratory),
            selectinload(BaselineAssessment.organism),
            selectinload(BaselineAssessment.antibiotic),
        )
        .where(BaselineAssessment.laboratory_id == laboratory_id)
    )

    if organism_id:
        stmt = stmt.where(BaselineAssessment.organism_id == organism_id)
    if antibiotic_id:
        stmt = stmt.where(BaselineAssessment.antibiotic_id == antibiotic_id)
    if integrity_status:
        stmt = stmt.where(BaselineAssessment.integrity_status == integrity_status.upper())

    stmt = stmt.order_by(BaselineAssessment.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/{assessment_id}",
    response_model=BaselineAssessmentResponse,
    summary="Get Baseline Assessment Details",
)
async def get_baseline(
    assessment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BaselineAssessment:
    """Retrieve full details, confidence intervals, and test outcomes for a baseline assessment."""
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

    await verify_laboratory_access(assessment.laboratory_id, current_user, db)
    return assessment


@router.post(
    "/{assessment_id}/override",
    response_model=BaselineAssessmentResponse,
    summary="Approve Review Override for Baseline",
)
async def approve_baseline_override(
    assessment_id: uuid.UUID,
    payload: BaselineOverrideRequest,
    current_user: User = Depends(
        require_role(
            UserRole.GLOBAL_ADMIN.value,
            UserRole.NETWORK_EPIDEMIOLOGIST.value,
            UserRole.LAB_DIRECTOR.value,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> BaselineAssessment:
    """
    Approve an epidemiological review override for a REVIEW baseline.
    Strictly forbidden for REJECTED baselines.
    """
    stmt = select(BaselineAssessment).where(BaselineAssessment.id == assessment_id)
    result = await db.execute(stmt)
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Baseline assessment not found.",
        )

    await verify_laboratory_access(assessment.laboratory_id, current_user, db, require_admin=True)

    updated = await BaselineAssessmentService.override_review_baseline(
        db=db,
        assessment_id=assessment_id,
        approving_user=current_user,
        justification=payload.justification,
        is_research_override=payload.is_research_override,
    )
    return updated

