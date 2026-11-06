"""
tests/backend/test_models.py
============================
Unit tests for SQLAlchemy ORM models: Organization, User, Laboratory,
and LaboratoryMembership.
Verifies constraints, cascade semantics, and relational integrity.
"""

import uuid
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.laboratory import FacilityType, Laboratory
from app.models.membership import LaboratoryMembership, LaboratoryPermission
from app.models.organization import Organization
from app.models.user import User, UserRole


@pytest.mark.asyncio
async def test_organization_creation_and_uniqueness(db_session: AsyncSession):
    """Verify Organization model creation and unique code constraint."""
    org1 = Organization(
        name="Org One",
        code="ORG_01",
        country_code="USA",
    )
    db_session.add(org1)
    await db_session.commit()
    assert org1.id is not None
    assert org1.created_at is not None

    # Duplicate code must fail
    org2 = Organization(
        name="Org One Duplicate",
        code="ORG_01",
        country_code="GBR",
    )
    db_session.add(org2)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_laboratory_uniqueness_per_organization(
    db_session: AsyncSession,
    test_organization: Organization,
):
    """Verify unique constraint on (organization_id, lab_code)."""
    lab1 = Laboratory(
        organization_id=test_organization.id,
        lab_code="LAB_01",
        name="Primary Lab",
        facility_type=FacilityType.HOSPITAL_CLINICAL,
        country="USA",
    )
    db_session.add(lab1)
    await db_session.commit()

    # Same lab_code in same organization should fail
    lab_duplicate = Laboratory(
        organization_id=test_organization.id,
        lab_code="LAB_01",
        name="Duplicate Lab",
        facility_type=FacilityType.COMMUNITY_CLINIC,
        country="USA",
    )
    db_session.add(lab_duplicate)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_user_email_uniqueness(
    db_session: AsyncSession,
    test_organization: Organization,
):
    """Verify user email uniqueness."""
    u1 = User(
        organization_id=test_organization.id,
        email="unique@sentinel.org",
        hashed_password="hash",
        full_name="User One",
        role=UserRole.LAB_TECHNICIAN.value,
    )
    db_session.add(u1)
    await db_session.commit()

    u2 = User(
        organization_id=test_organization.id,
        email="unique@sentinel.org",
        hashed_password="hash2",
        full_name="User Two",
        role=UserRole.LAB_DIRECTOR.value,
    )
    db_session.add(u2)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_membership_uniqueness_and_relationships(
    db_session: AsyncSession,
    test_user: User,
    test_laboratory: Laboratory,
):
    """Verify LaboratoryMembership unique constraint and relationships."""
    membership = LaboratoryMembership(
        user_id=test_user.id,
        laboratory_id=test_laboratory.id,
        permission_level=LaboratoryPermission.ADMIN,
    )
    db_session.add(membership)
    await db_session.commit()

    # Duplicate membership for same user and lab must fail
    dup_membership = LaboratoryMembership(
        user_id=test_user.id,
        laboratory_id=test_laboratory.id,
        permission_level=LaboratoryPermission.READ_ONLY,
    )
    db_session.add(dup_membership)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_organization_cascade_delete(
    db_session: AsyncSession,
    test_organization: Organization,
    test_user: User,
    test_laboratory: Laboratory,
):
    """Verify deleting an organization cascades to its laboratories and users."""
    org_id = test_organization.id
    user_id = test_user.id
    lab_id = test_laboratory.id

    # Create membership
    membership = LaboratoryMembership(
        user_id=user_id,
        laboratory_id=lab_id,
        permission_level=LaboratoryPermission.READ_ONLY,
    )
    db_session.add(membership)
    await db_session.commit()

    # Delete organization
    await db_session.delete(test_organization)
    await db_session.commit()

    # Verify user and lab are deleted
    user_query = await db_session.execute(select(User).where(User.id == user_id))
    assert user_query.scalar_one_or_none() is None

    lab_query = await db_session.execute(select(Laboratory).where(Laboratory.id == lab_id))
    assert lab_query.scalar_one_or_none() is None

    mem_query = await db_session.execute(
        select(LaboratoryMembership).where(
            LaboratoryMembership.user_id == user_id,
            LaboratoryMembership.laboratory_id == lab_id,
        )
    )
    assert mem_query.scalar_one_or_none() is None
