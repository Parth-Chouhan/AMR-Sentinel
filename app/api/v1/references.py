"""
app/api/v1/references.py
========================
Endpoints for standardized microbiology dictionaries:
organisms, antibiotics, testing methods, and breakpoint standards.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.reference import Antibiotic, Organism, TestingMethod, TestingStandard
from app.models.user import User
from app.schemas.reference import (
    AntibioticResponse,
    OrganismResponse,
    TestingMethodResponse,
    TestingStandardResponse,
)

router = APIRouter()


@router.get("/organisms", response_model=List[OrganismResponse], summary="List Organisms")
async def list_organisms(
    group: Optional[str] = Query(default=None),
    genus: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[Organism]:
    """List standardized bacterial taxonomy dictionary records."""
    stmt = select(Organism)
    if group:
        stmt = stmt.where(Organism.organism_group.ilike(f"%{group}%"))
    if genus:
        stmt = stmt.where(Organism.genus.ilike(f"%{genus}%"))
    if search:
        stmt = stmt.where(Organism.scientific_name.ilike(f"%{search}%"))

    stmt = stmt.order_by(Organism.scientific_name)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/antibiotics", response_model=List[AntibioticResponse], summary="List Antibiotics")
async def list_antibiotics(
    drug_class: Optional[str] = Query(default=None),
    code: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[Antibiotic]:
    """List standardized antimicrobial agent dictionary records."""
    stmt = select(Antibiotic)
    if drug_class:
        stmt = stmt.where(Antibiotic.drug_class.ilike(f"%{drug_class}%"))
    if code:
        stmt = stmt.where(Antibiotic.code.ilike(code))
    if search:
        stmt = stmt.where(
            (Antibiotic.name.ilike(f"%{search}%")) | (Antibiotic.code.ilike(f"%{search}%"))
        )

    stmt = stmt.order_by(Antibiotic.name)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/testing-methods", response_model=List[TestingMethodResponse], summary="List Testing Methods")
async def list_testing_methods(
    method_type: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[TestingMethod]:
    """List registered AST testing platforms and methods."""
    stmt = select(TestingMethod)
    if method_type:
        stmt = stmt.where(TestingMethod.method_type.ilike(method_type))

    stmt = stmt.order_by(TestingMethod.platform_name)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/testing-standards", response_model=List[TestingStandardResponse], summary="List Testing Standards")
async def list_testing_standards(
    organization: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[TestingStandard]:
    """List registered breakpoint standards (CLSI, EUCAST)."""
    stmt = select(TestingStandard)
    if organization:
        stmt = stmt.where(TestingStandard.standard_organization.ilike(organization))

    stmt = stmt.order_by(TestingStandard.publication_year.desc())
    result = await db.execute(stmt)
    return result.scalars().all()
