"""
tests/backend/conftest.py
=========================
Pytest fixtures for backend integration and unit tests.
Uses an isolated in-memory SQLite database with SQLite foreign key enforcement
and FastAPI dependency overrides.
"""

from typing import AsyncGenerator
import uuid
import pytest
import pytest_asyncio
import httpx
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.database import get_db
from app.main import app
from app.models.base import Base
from app.models.laboratory import FacilityType, Laboratory
from app.models.membership import LaboratoryMembership
from app.models.organization import Organization
from app.models.reference import Antibiotic, Organism
from app.models.user import User, UserRole

# Isolated in-memory async SQLite engine
test_engine: AsyncEngine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(test_engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforce foreign key constraints in SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(autouse=True)
async def setup_test_db():
    """Create all database tables before each test and drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an independent test database session."""
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Provide an asynchronous HTTP test client bound to FastAPI application."""
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_organization(db_session: AsyncSession) -> Organization:
    """Create and persist a default test organization."""
    org = Organization(
        id=uuid.uuid4(),
        name="Sentinel National Surveillance Network",
        code="SENTINEL_NAT",
        country_code="USA",
    )
    db_session.add(org)
    await db_session.commit()
    await db_session.refresh(org)
    return org


@pytest_asyncio.fixture
async def test_laboratory(db_session: AsyncSession, test_organization: Organization) -> Laboratory:
    """Create and persist a default test laboratory."""
    lab = Laboratory(
        id=uuid.uuid4(),
        organization_id=test_organization.id,
        lab_code="LAB_ALPHA",
        name="Alpha Surveillance Reference Lab",
        facility_type=FacilityType.REFERENCE_LAB,
        country="USA",
        subregion="Metro East",
        is_active=True,
    )
    db_session.add(lab)
    await db_session.commit()
    await db_session.refresh(lab)
    return lab


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession, test_organization: Organization) -> User:
    """Create and persist a standard lab technician user."""
    user = User(
        id=uuid.uuid4(),
        organization_id=test_organization.id,
        email="technician@sentinel.org",
        hashed_password=hash_password("password123"),
        full_name="Alex Technician",
        role=UserRole.LAB_TECHNICIAN.value,
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_admin(db_session: AsyncSession, test_organization: Organization) -> User:
    """Create and persist a global admin user."""
    admin = User(
        id=uuid.uuid4(),
        organization_id=test_organization.id,
        email="admin@sentinel.org",
        hashed_password=hash_password("adminpassword123"),
        full_name="Chief Administrator",
        role=UserRole.GLOBAL_ADMIN.value,
        is_active=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    return admin


@pytest_asyncio.fixture
async def user_token(test_user: User) -> str:
    """Generate a valid JWT token for test_user."""
    claims = {
        "org_id": str(test_user.organization_id),
        "role": test_user.role,
    }
    return create_access_token(subject=str(test_user.id), claims=claims)


@pytest_asyncio.fixture
async def admin_token(test_admin: User) -> str:
    """Generate a valid JWT token for test_admin."""
    claims = {
        "org_id": str(test_admin.organization_id),
        "role": test_admin.role,
    }
    return create_access_token(subject=str(test_admin.id), claims=claims)


@pytest_asyncio.fixture
async def user_headers(user_token: str) -> dict:
    """Return authorization headers for test_user."""
    return {"Authorization": f"Bearer {user_token}"}


@pytest_asyncio.fixture
async def admin_headers(admin_token: str) -> dict:
    """Return authorization headers for test_admin."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest_asyncio.fixture
async def test_organism(db_session: AsyncSession) -> Organism:
    """Create and persist a reference organism."""
    org = Organism(
        id=uuid.uuid4(),
        tax_id=573,
        organism_group="Klebsiella pneumoniae",
        scientific_name="Klebsiella pneumoniae",
        genus="Klebsiella",
        species="pneumoniae",
    )
    db_session.add(org)
    await db_session.commit()
    await db_session.refresh(org)
    return org


@pytest_asyncio.fixture
async def test_antibiotic(db_session: AsyncSession) -> Antibiotic:
    """Create and persist a reference antibiotic."""
    abx = Antibiotic(
        id=uuid.uuid4(),
        name="Meropenem",
        code="MEM",
        drug_class="Carbapenems",
        atc_code="J01DH02",
    )
    db_session.add(abx)
    await db_session.commit()
    await db_session.refresh(abx)
    return abx


@pytest_asyncio.fixture
async def external_organization(db_session: AsyncSession) -> Organization:
    """Create a separate external organization to test data isolation."""
    org = Organization(
        id=uuid.uuid4(),
        name="External Hospital System",
        code="EXT_HOSP",
        country_code="FRA",
    )
    db_session.add(org)
    await db_session.commit()
    await db_session.refresh(org)
    return org


@pytest_asyncio.fixture
async def external_laboratory(
    db_session: AsyncSession,
    external_organization: Organization,
) -> Laboratory:
    """Create a laboratory belonging to the external organization."""
    lab = Laboratory(
        id=uuid.uuid4(),
        organization_id=external_organization.id,
        lab_code="EXT_LAB_01",
        name="External Microbiology Center",
        facility_type=FacilityType.HOSPITAL_CLINICAL,
        country="France",
        is_active=True,
    )
    db_session.add(lab)
    await db_session.commit()
    await db_session.refresh(lab)
    return lab
