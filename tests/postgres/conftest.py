"""
tests/postgres/conftest.py
==========================
Pytest configuration and fixtures for live PostgreSQL integration tests.
Uses settings.TEST_DATABASE_URL and settings.TEST_DATABASE_SYNC_URL against
the dedicated amr_sentinel_test database.
"""

from typing import AsyncGenerator
import uuid
import pytest
import pytest_asyncio
import httpx
from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)

from app.config import settings
from app.core.security import create_access_token, hash_password
from app.database import get_db
from app.main import app
from app.models.laboratory import FacilityType, Laboratory
from app.models.organization import Organization
from app.models.reference import Antibiotic, Organism
from app.models.user import User, UserRole

# Ensure pytest marks all tests in this directory as postgres
pytestmark = pytest.mark.postgres

# Engine created with NullPool to prevent asyncpg connection leaking across asyncio test event loops
pg_engine: AsyncEngine = create_async_engine(
    settings.TEST_DATABASE_URL or "postgresql+asyncpg://localhost:5432/amr_sentinel_test",
    poolclass=NullPool,
    future=True,
)


@pytest.fixture(scope="session", autouse=True)
def check_postgres_env():
    """Verify that PostgreSQL test database configuration is provided and connectable."""
    if not settings.TEST_DATABASE_URL or not settings.TEST_DATABASE_SYNC_URL:
        pytest.fail(
            "TEST_DATABASE_URL and TEST_DATABASE_SYNC_URL must be configured in environment or .env "
            "to run PostgreSQL integration tests."
        )


@pytest_asyncio.fixture
async def pg_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide an isolated PostgreSQL database session wrapped in a transaction
    with join_transaction_mode='create_savepoint' so that application commits
    operate inside a savepoint and are cleanly rolled back at test teardown.
    """
    async with pg_engine.connect() as conn:
        trans = await conn.begin()
        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        yield session
        await session.close()
        await trans.rollback()


@pytest_asyncio.fixture
async def pg_client(pg_session: AsyncSession) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Provide an asynchronous HTTP client with get_db dependency overridden to pg_session."""
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield pg_session

    app.dependency_overrides[get_db] = override_get_db
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def pg_organization(pg_session: AsyncSession) -> Organization:
    """Create and persist a test organization in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    org = Organization(
        id=uuid.uuid4(),
        name=f"PG Surveillance Network {suffix}",
        code=f"PG_NET_{suffix.upper()}",
        country_code="USA",
    )
    pg_session.add(org)
    await pg_session.flush()
    return org


@pytest_asyncio.fixture
async def pg_laboratory(pg_session: AsyncSession, pg_organization: Organization) -> Laboratory:
    """Create and persist a test laboratory in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    lab = Laboratory(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        lab_code=f"LAB_PG_{suffix.upper()}",
        name=f"PG Reference Laboratory {suffix}",
        facility_type=FacilityType.REFERENCE_LAB,
        country="USA",
        subregion="Metro Region",
        is_active=True,
    )
    pg_session.add(lab)
    await pg_session.flush()
    return lab


@pytest_asyncio.fixture
async def pg_user(pg_session: AsyncSession, pg_organization: Organization) -> User:
    """Create and persist a standard technician user in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    user = User(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        email=f"tech_{suffix}@pgsentinel.org",
        hashed_password=hash_password("password123"),
        full_name="Postgres Technician",
        role=UserRole.LAB_TECHNICIAN.value,
        is_active=True,
    )
    pg_session.add(user)
    await pg_session.flush()
    return user


@pytest_asyncio.fixture
async def pg_admin(pg_session: AsyncSession, pg_organization: Organization) -> User:
    """Create and persist a global admin user in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    admin = User(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        email=f"admin_{suffix}@pgsentinel.org",
        hashed_password=hash_password("adminpassword123"),
        full_name="Postgres Administrator",
        role=UserRole.GLOBAL_ADMIN.value,
        is_active=True,
    )
    pg_session.add(admin)
    await pg_session.flush()
    return admin


@pytest_asyncio.fixture
async def pg_director(pg_session: AsyncSession, pg_organization: Organization) -> User:
    """Create and persist a laboratory director user in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    director = User(
        id=uuid.uuid4(),
        organization_id=pg_organization.id,
        email=f"director_{suffix}@pgsentinel.org",
        hashed_password=hash_password("directorpass123"),
        full_name="Postgres Lab Director",
        role=UserRole.LAB_DIRECTOR.value,
        is_active=True,
    )
    pg_session.add(director)
    await pg_session.flush()
    return director


@pytest_asyncio.fixture
async def pg_membership(
    pg_session: AsyncSession,
    pg_user: User,
    pg_laboratory: Laboratory,
) -> LaboratoryMembership:
    """Create and persist a LaboratoryMembership granting ADMIN permission to pg_user."""
    from app.models.membership import LaboratoryMembership, LaboratoryPermission
    membership = LaboratoryMembership(
        id=uuid.uuid4(),
        user_id=pg_user.id,
        laboratory_id=pg_laboratory.id,
        permission_level=LaboratoryPermission.ADMIN,
    )
    pg_session.add(membership)
    await pg_session.flush()
    return membership


@pytest_asyncio.fixture
async def pg_user_headers(pg_user: User) -> dict:
    """Return authorization headers for pg_user."""
    claims = {
        "org_id": str(pg_user.organization_id),
        "role": pg_user.role,
    }
    token = create_access_token(subject=str(pg_user.id), claims=claims)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def pg_director_headers(pg_director: User) -> dict:
    """Return authorization headers for pg_director."""
    claims = {
        "org_id": str(pg_director.organization_id),
        "role": pg_director.role,
    }
    token = create_access_token(subject=str(pg_director.id), claims=claims)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def pg_admin_headers(pg_admin: User) -> dict:
    """Return authorization headers for pg_admin."""
    claims = {
        "org_id": str(pg_admin.organization_id),
        "role": pg_admin.role,
    }
    token = create_access_token(subject=str(pg_admin.id), claims=claims)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def pg_organism(pg_session: AsyncSession) -> Organism:
    """Create and persist a test reference organism in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    org = Organism(
        id=uuid.uuid4(),
        tax_id=573,
        organism_group="Klebsiella pneumoniae",
        scientific_name=f"Klebsiella pneumoniae pg_{suffix}",
        genus="Klebsiella",
        species="pneumoniae",
    )
    pg_session.add(org)
    await pg_session.flush()
    return org


@pytest_asyncio.fixture
async def pg_antibiotic(pg_session: AsyncSession) -> Antibiotic:
    """Create and persist a test reference antibiotic in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    abx = Antibiotic(
        id=uuid.uuid4(),
        name=f"Meropenem PG {suffix}",
        code=f"MEM_{suffix.upper()}",
        drug_class="Carbapenems",
        atc_code="J01DH02",
    )
    pg_session.add(abx)
    await pg_session.flush()
    return abx


@pytest_asyncio.fixture
async def pg_external_organization(pg_session: AsyncSession) -> Organization:
    """Create a separate external organization to test data isolation in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    org = Organization(
        id=uuid.uuid4(),
        name=f"External PG Hospital {suffix}",
        code=f"EXT_{suffix.upper()}",
        country_code="FRA",
    )
    pg_session.add(org)
    await pg_session.flush()
    return org


@pytest_asyncio.fixture
async def pg_external_laboratory(
    pg_session: AsyncSession,
    pg_external_organization: Organization,
) -> Laboratory:
    """Create a laboratory belonging to the external organization in PostgreSQL."""
    suffix = uuid.uuid4().hex[:6]
    lab = Laboratory(
        id=uuid.uuid4(),
        organization_id=pg_external_organization.id,
        lab_code=f"EXT_LAB_{suffix.upper()}",
        name=f"External PG Lab {suffix}",
        facility_type=FacilityType.HOSPITAL_CLINICAL,
        country="France",
        is_active=True,
    )
    pg_session.add(lab)
    await pg_session.flush()
    return lab
