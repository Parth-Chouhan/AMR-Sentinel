"""
app/api/v1/laboratories.py
==========================
Laboratory management endpoints: facility registration, inspection, and updates.
Enforces multi-tenant organization boundary and role-based access control.
"""

from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_role
from app.database import get_db
from app.models.laboratory import Laboratory
from app.models.membership import LaboratoryMembership, LaboratoryPermission
from app.models.user import User, UserRole
from app.schemas.laboratory import LaboratoryCreate, LaboratoryResponse, LaboratoryUpdate

router = APIRouter()


async def verify_laboratory_access(
    laboratory_id: uuid.UUID,
    current_user: User,
    db: AsyncSession,
    require_admin: bool = False,
) -> Laboratory:
    """
    Ensure the laboratory exists, belongs to the current user's organization,
    and the user has appropriate laboratory-level permissions.
    """
    stmt = select(Laboratory).where(Laboratory.id == laboratory_id)
    result = await db.execute(stmt)
    lab = result.scalar_one_or_none()

    if not lab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Laboratory not found.",
        )

    # Multi-tenant isolation: GLOBAL_ADMIN can cross org boundaries; all others strictly confined
    if current_user.role != UserRole.GLOBAL_ADMIN.value:
        if lab.organization_id != current_user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Laboratory not found.",
            )

    # Granular permission check for non-administrative roles
    if current_user.role in {UserRole.LAB_TECHNICIAN.value}:
        mem_stmt = select(LaboratoryMembership).where(
            LaboratoryMembership.laboratory_id == laboratory_id,
            LaboratoryMembership.user_id == current_user.id,
        )
        mem_result = await db.execute(mem_stmt)
        membership = mem_result.scalar_one_or_none()
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User is not an assigned member of this laboratory.",
            )
        if require_admin and membership.permission_level != LaboratoryPermission.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrative laboratory permissions required.",
            )

    return lab


@router.get("", response_model=List[LaboratoryResponse], summary="List Laboratories")
async def list_laboratories(
    is_active: Optional[bool] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[Laboratory]:
    """Retrieve all laboratories belonging to the authenticated user's organization."""
    stmt = select(Laboratory)
    if current_user.role != UserRole.GLOBAL_ADMIN.value:
        stmt = stmt.where(Laboratory.organization_id == current_user.organization_id)

    if is_active is not None:
        stmt = stmt.where(Laboratory.is_active == is_active)

    stmt = stmt.order_by(Laboratory.lab_code)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=LaboratoryResponse, status_code=status.HTTP_201_CREATED, summary="Create Laboratory")
async def create_laboratory(
    lab_in: LaboratoryCreate,
    current_user: User = Depends(
        require_role(
            UserRole.GLOBAL_ADMIN.value,
            UserRole.NETWORK_EPIDEMIOLOGIST.value,
            UserRole.LAB_DIRECTOR.value,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> Laboratory:
    """Register a new diagnostic testing laboratory within the current user's organization."""
    org_id = lab_in.organization_id or current_user.organization_id

    # Non-global admins can only create labs in their own organization
    if current_user.role != UserRole.GLOBAL_ADMIN.value and org_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create a laboratory for an external organization.",
        )

    # Check unique constraint on (organization_id, lab_code)
    existing_stmt = select(Laboratory).where(
        Laboratory.organization_id == org_id,
        Laboratory.lab_code == lab_in.lab_code,
    )
    existing_res = await db.execute(existing_stmt)
    if existing_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Laboratory with code '{lab_in.lab_code}' already exists in this organization.",
        )

    lab = Laboratory(
        organization_id=org_id,
        lab_code=lab_in.lab_code,
        name=lab_in.name,
        facility_type=lab_in.facility_type,
        country=lab_in.country,
        subregion=lab_in.subregion,
        city=lab_in.city,
        is_active=lab_in.is_active,
    )
    db.add(lab)
    await db.commit()
    await db.refresh(lab)
    return lab


@router.get("/{laboratory_id}", response_model=LaboratoryResponse, summary="Get Laboratory")
async def get_laboratory(
    laboratory_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Laboratory:
    """Retrieve details for a specific laboratory."""
    return await verify_laboratory_access(laboratory_id, current_user, db)


@router.patch("/{laboratory_id}", response_model=LaboratoryResponse, summary="Update Laboratory")
async def update_laboratory(
    laboratory_id: uuid.UUID,
    update_data: LaboratoryUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Laboratory:
    """Update metadata for an existing laboratory."""
    lab = await verify_laboratory_access(laboratory_id, current_user, db, require_admin=True)

    data = update_data.model_dump(exclude_unset=True)
    for field, val in data.items():
        setattr(lab, field, val)

    await db.commit()
    await db.refresh(lab)
    return lab
