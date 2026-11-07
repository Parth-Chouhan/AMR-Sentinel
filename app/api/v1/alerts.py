"""
app/api/v1/alerts.py
===================
Surveillance alerts management: inspection, epidemiological review, and lifecycle transitions.
"""

from datetime import datetime, timezone
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.laboratories import verify_laboratory_access
from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.surveillance import AlertStatus, SurveillanceAlert
from app.models.user import User
from app.schemas.surveillance import AlertStatusUpdateRequest, SurveillanceAlertResponse

router = APIRouter()


@router.get(
    "",
    response_model=List[SurveillanceAlertResponse],
    summary="List Surveillance Alerts",
)
async def list_alerts(
    laboratory_id: uuid.UUID = Query(...),
    alert_status: Optional[str] = Query(default=None),
    organism_id: Optional[uuid.UUID] = Query(default=None),
    antibiotic_id: Optional[uuid.UUID] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[SurveillanceAlert]:
    """Retrieve actionable surveillance alerts for an authorized facility."""
    await verify_laboratory_access(laboratory_id, current_user, db)

    stmt = (
        select(SurveillanceAlert)
        .options(
            selectinload(SurveillanceAlert.laboratory),
            selectinload(SurveillanceAlert.organism),
            selectinload(SurveillanceAlert.antibiotic),
        )
        .where(SurveillanceAlert.laboratory_id == laboratory_id)
    )

    if alert_status:
        stmt = stmt.where(SurveillanceAlert.alert_status == alert_status.upper())
    if organism_id:
        stmt = stmt.where(SurveillanceAlert.organism_id == organism_id)
    if antibiotic_id:
        stmt = stmt.where(SurveillanceAlert.antibiotic_id == antibiotic_id)

    stmt = stmt.order_by(SurveillanceAlert.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/{alert_id}",
    response_model=SurveillanceAlertResponse,
    summary="Get Surveillance Alert Details",
)
async def get_alert(
    alert_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SurveillanceAlert:
    """Retrieve details for a single surveillance alert."""
    stmt = (
        select(SurveillanceAlert)
        .options(
            selectinload(SurveillanceAlert.laboratory),
            selectinload(SurveillanceAlert.organism),
            selectinload(SurveillanceAlert.antibiotic),
        )
        .where(SurveillanceAlert.id == alert_id)
    )
    result = await db.execute(stmt)
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Surveillance alert not found.",
        )

    await verify_laboratory_access(alert.laboratory_id, current_user, db)
    return alert


@router.patch(
    "/{alert_id}/status",
    response_model=SurveillanceAlertResponse,
    summary="Update Alert Lifecycle Status",
)
async def update_alert_status(
    alert_id: uuid.UUID,
    payload: AlertStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SurveillanceAlert:
    """
    Update the operational lifecycle status of a surveillance alert.
    Requires justification reason when marking as DISMISSED.
    """
    stmt = (
        select(SurveillanceAlert)
        .options(
            selectinload(SurveillanceAlert.laboratory),
            selectinload(SurveillanceAlert.organism),
            selectinload(SurveillanceAlert.antibiotic),
        )
        .where(SurveillanceAlert.id == alert_id)
        .with_for_update()
    )
    result = await db.execute(stmt)
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Surveillance alert not found.",
        )

    await verify_laboratory_access(alert.laboratory_id, current_user, db)

    current_status = alert.alert_status
    target_status = payload.status.value
    now = datetime.now(timezone.utc)

    # Valid lifecycle status state machine transitions
    ALLOWED_TRANSITIONS = {
        AlertStatus.NEW.value: {
            AlertStatus.ACKNOWLEDGED.value,
            AlertStatus.UNDER_INVESTIGATION.value,
            AlertStatus.RESOLVED.value,
            AlertStatus.DISMISSED.value,
        },
        AlertStatus.ACKNOWLEDGED.value: {
            AlertStatus.UNDER_INVESTIGATION.value,
            AlertStatus.RESOLVED.value,
            AlertStatus.DISMISSED.value,
        },
        AlertStatus.UNDER_INVESTIGATION.value: {
            AlertStatus.ACKNOWLEDGED.value,
            AlertStatus.RESOLVED.value,
            AlertStatus.DISMISSED.value,
        },
        AlertStatus.RESOLVED.value: {
            AlertStatus.UNDER_INVESTIGATION.value,  # Reopen for investigation
            AlertStatus.ACKNOWLEDGED.value,
        },
        AlertStatus.DISMISSED.value: {
            AlertStatus.UNDER_INVESTIGATION.value,  # Reopen for investigation
            AlertStatus.ACKNOWLEDGED.value,
        },
    }

    if target_status != current_status:
        allowed = ALLOWED_TRANSITIONS.get(current_status, set())
        if target_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid alert lifecycle status transition from '{current_status}' to '{target_status}'.",
            )

    # Dismissal requires explicit non-empty rationale
    if target_status == AlertStatus.DISMISSED.value:
        if not payload.dismissal_reason or not payload.dismissal_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A documented dismissal reason is mandatory when dismissing a surveillance alert.",
            )
        alert.dismissal_reason = payload.dismissal_reason.strip()

    if payload.investigation_notes:
        alert.investigation_notes = payload.investigation_notes.strip()

    # Preserve and record audit timestamps and actors
    if target_status == AlertStatus.ACKNOWLEDGED.value:
        if not alert.acknowledged_by_user_id:
            alert.acknowledged_by_user_id = current_user.id
            alert.acknowledged_at = now
    elif target_status in (AlertStatus.RESOLVED.value, AlertStatus.DISMISSED.value):
        alert.resolved_by_user_id = current_user.id
        alert.resolved_at = now

    alert.alert_status = target_status
    await db.commit()
    await db.refresh(alert)
    return alert

