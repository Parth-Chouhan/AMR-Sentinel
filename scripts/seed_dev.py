r"""
scripts/seed_dev.py
===================
Standalone, idempotent development database seeding script for AMR Sentinel.
Provisions safe development accounts, an organization, a laboratory, laboratory
memberships, and reference microbiology entities without modifying or overwriting
existing records.

Passwords must be provided via environment variables:
    - AMR_DEV_ADMIN_PASSWORD
    - AMR_DEV_DIRECTOR_PASSWORD

Usage:
    # Set environment variables in PowerShell:
    $env:AMR_DEV_ADMIN_PASSWORD = "your-local-admin-password"
    $env:AMR_DEV_DIRECTOR_PASSWORD = "your-local-director-password"

    # Seed default active database (DATABASE_URL in .env, e.g. SQLite or PostgreSQL):
    .\.venv\Scripts\python.exe -m scripts.seed_dev

    # Seed PostgreSQL database explicitly (using TEST_DATABASE_URL in .env):
    .\.venv\Scripts\python.exe -m scripts.seed_dev --postgres

    # Seed an arbitrary database URL:
    .\.venv\Scripts\python.exe -m scripts.seed_dev --database-url "postgresql+asyncpg://..."
"""

import argparse
import asyncio
import os
import sys
import urllib.parse
import uuid
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.core.security import hash_password
from app.models.laboratory import FacilityType, Laboratory
from app.models.membership import LaboratoryMembership, LaboratoryPermission
from app.models.organization import Organization
from app.models.reference import Antibiotic, Organism
from app.models.user import User, UserRole
from app.services.auth_service import authenticate_user


def get_safe_target_info(url_str: str) -> str:
    """Format connection target info without exposing credentials."""
    parsed = urllib.parse.urlsplit(url_str)
    host_str = parsed.hostname or "local"
    if parsed.port:
        host_str += f":{parsed.port}"
    db_name = parsed.path.strip("/") or "in-memory"
    return f"dialect='{parsed.scheme}', host='{host_str}', database='{db_name}'"


def get_required_dev_passwords() -> Tuple[str, str]:
    """
    Read development account passwords from environment variables.
    Refuses to execute if either variable is missing or empty.
    """
    admin_password = os.environ.get("AMR_DEV_ADMIN_PASSWORD", "").strip()
    director_password = os.environ.get("AMR_DEV_DIRECTOR_PASSWORD", "").strip()

    missing = []
    if not admin_password:
        missing.append("AMR_DEV_ADMIN_PASSWORD")
    if not director_password:
        missing.append("AMR_DEV_DIRECTOR_PASSWORD")

    if missing:
        raise ValueError(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            "Refusing to seed development accounts without explicit credentials."
        )

    return admin_password, director_password


async def seed_development_environment(
    target_url: str,
    admin_password: Optional[str] = None,
    director_password: Optional[str] = None,
) -> None:
    """
    Idempotently seed the target database with development accounts and initial reference data.
    Rolls back automatically if any exception occurs. Never mutates or deletes existing rows.
    """
    if admin_password is None or director_password is None:
        admin_password, director_password = get_required_dev_passwords()

    print("=" * 70)
    print("AMR Sentinel — Development Database Seeder")
    print("=" * 70)
    print(f"Target: {get_safe_target_info(target_url)}")
    print("-" * 70)

    connect_args = {}
    if "sqlite" in target_url.lower():
        connect_args["check_same_thread"] = False

    engine: AsyncEngine = create_async_engine(
        target_url,
        echo=False,
        connect_args=connect_args,
        future=True,
    )
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    try:
        async with session_factory() as session:
            # -------------------------------------------------------------------
            # 1. Organization
            # -------------------------------------------------------------------
            org_stmt = select(Organization).where(Organization.code == "SENTINEL_NAT")
            res = await session.execute(org_stmt)
            org = res.scalar_one_or_none()

            if not org:
                org = Organization(
                    id=uuid.uuid4(),
                    name="Sentinel National Surveillance Network",
                    code="SENTINEL_NAT",
                    country_code="USA",
                )
                session.add(org)
                await session.flush()
                print(f"[CREATED] Organization: {org.name} ({org.code})")
            else:
                print(f"[EXISTS]  Organization: {org.name} ({org.code})")

            # -------------------------------------------------------------------
            # 2. Laboratory
            # -------------------------------------------------------------------
            lab_stmt = select(Laboratory).where(
                Laboratory.organization_id == org.id,
                Laboratory.lab_code == "LAB_ALPHA",
            )
            res = await session.execute(lab_stmt)
            lab = res.scalar_one_or_none()

            if not lab:
                lab = Laboratory(
                    id=uuid.uuid4(),
                    organization_id=org.id,
                    lab_code="LAB_ALPHA",
                    name="Alpha Surveillance Reference Lab",
                    facility_type=FacilityType.REFERENCE_LAB,
                    country="USA",
                    subregion="Metro Region",
                    city="Capital",
                    is_active=True,
                )
                session.add(lab)
                await session.flush()
                print(f"[CREATED] Laboratory:   {lab.name} ({lab.lab_code})")
            else:
                print(f"[EXISTS]  Laboratory:   {lab.name} ({lab.lab_code})")

            # -------------------------------------------------------------------
            # 3. Users (Admin and Director)
            # -------------------------------------------------------------------
            admin_stmt = select(User).where(User.email == "admin@sentinel.org")
            res = await session.execute(admin_stmt)
            admin_user = res.scalar_one_or_none()
            admin_created = False

            if not admin_user:
                admin_user = User(
                    id=uuid.uuid4(),
                    organization_id=org.id,
                    email="admin@sentinel.org",
                    hashed_password=hash_password(admin_password),
                    full_name="Chief Administrator",
                    role=UserRole.GLOBAL_ADMIN.value,
                    is_active=True,
                )
                session.add(admin_user)
                await session.flush()
                admin_created = True
                print(f"[CREATED] User:         {admin_user.email} (Role: {admin_user.role})")
            else:
                print(f"[EXISTS]  User:         {admin_user.email} (Role: {admin_user.role}) — credentials preserved")

            director_stmt = select(User).where(User.email == "director@sentinel.org")
            res = await session.execute(director_stmt)
            director_user = res.scalar_one_or_none()
            director_created = False

            if not director_user:
                director_user = User(
                    id=uuid.uuid4(),
                    organization_id=org.id,
                    email="director@sentinel.org",
                    hashed_password=hash_password(director_password),
                    full_name="Dr. Elena Vance",
                    role=UserRole.LAB_DIRECTOR.value,
                    is_active=True,
                )
                session.add(director_user)
                await session.flush()
                director_created = True
                print(f"[CREATED] User:         {director_user.email} (Role: {director_user.role})")
            else:
                print(f"[EXISTS]  User:         {director_user.email} (Role: {director_user.role}) — credentials preserved")

            # -------------------------------------------------------------------
            # 4. Laboratory Memberships
            # -------------------------------------------------------------------
            for u in [admin_user, director_user]:
                mem_stmt = select(LaboratoryMembership).where(
                    LaboratoryMembership.user_id == u.id,
                    LaboratoryMembership.laboratory_id == lab.id,
                )
                res = await session.execute(mem_stmt)
                membership = res.scalar_one_or_none()

                if not membership:
                    membership = LaboratoryMembership(
                        id=uuid.uuid4(),
                        user_id=u.id,
                        laboratory_id=lab.id,
                        permission_level=LaboratoryPermission.ADMIN,
                    )
                    session.add(membership)
                    await session.flush()
                    print(f"[CREATED] Membership:   {u.email} -> {lab.lab_code} (ADMIN)")
                else:
                    print(f"[EXISTS]  Membership:   {u.email} -> {lab.lab_code} ({membership.permission_level})")

            # -------------------------------------------------------------------
            # 5. Reference Microorganisms
            # -------------------------------------------------------------------
            org_ref_stmt = select(Organism).where(
                Organism.scientific_name == "Klebsiella pneumoniae"
            )
            res = await session.execute(org_ref_stmt)
            organism = res.scalar_one_or_none()

            if not organism:
                organism = Organism(
                    id=uuid.uuid4(),
                    tax_id=573,
                    organism_group="Klebsiella pneumoniae",
                    scientific_name="Klebsiella pneumoniae",
                    genus="Klebsiella",
                    species="pneumoniae",
                )
                session.add(organism)
                await session.flush()
                print(f"[CREATED] Reference:    {organism.scientific_name}")
            else:
                print(f"[EXISTS]  Reference:    {organism.scientific_name}")

            # -------------------------------------------------------------------
            # 6. Reference Antibiotics
            # -------------------------------------------------------------------
            abx_ref_stmt = select(Antibiotic).where(Antibiotic.code == "CPM")
            res = await session.execute(abx_ref_stmt)
            antibiotic = res.scalar_one_or_none()

            if not antibiotic:
                antibiotic = Antibiotic(
                    id=uuid.uuid4(),
                    code="CPM",
                    name="Cefepime",
                    drug_class="Cephalosporins",
                )
                session.add(antibiotic)
                await session.flush()
                print(f"[CREATED] Reference:    {antibiotic.name} ({antibiotic.code})")
            else:
                print(f"[EXISTS]  Reference:    {antibiotic.name} ({antibiotic.code})")

            # Commit all changes atomically
            await session.commit()
            print("-" * 70)
            print("[COMMITTED] All seed operations committed successfully.")

            # -------------------------------------------------------------------
            # 7. Post-Seed Verification
            # -------------------------------------------------------------------
            print("-" * 70)
            print("Verifying authentication...")

            if admin_created:
                admin_auth = await authenticate_user(session, "admin@sentinel.org", admin_password)
                if admin_auth and admin_auth.is_active:
                    print("  [PASS] admin@sentinel.org: Authenticated successfully (Role: GLOBAL_ADMIN).")
                else:
                    print("  [FAIL] admin@sentinel.org: Failed authentication test!")
                    sys.exit(1)
            else:
                print("  [SKIP] admin@sentinel.org: Existing account preserved; skipped password check.")

            if director_created:
                director_auth = await authenticate_user(session, "director@sentinel.org", director_password)
                if director_auth and director_auth.is_active:
                    print("  [PASS] director@sentinel.org: Authenticated successfully (Role: LAB_DIRECTOR).")
                else:
                    print("  [FAIL] director@sentinel.org: Failed authentication test!")
                    sys.exit(1)
            else:
                print("  [SKIP] director@sentinel.org: Existing account preserved; skipped password check.")

            print("=" * 70)
            print("Development environment is ready.")
            print("Provisioned Accounts:")
            print("  1. Global Admin: admin@sentinel.org    (password from AMR_DEV_ADMIN_PASSWORD)")
            print("  2. Lab Director: director@sentinel.org (password from AMR_DEV_DIRECTOR_PASSWORD)")
            print("=" * 70)

    except Exception as exc:
        print(f"[ERROR] Database seeding aborted due to error: {exc}", file=sys.stderr)
        raise
    finally:
        await engine.dispose()


def resolve_target_url(use_postgres: bool, explicit_url: Optional[str]) -> str:
    """Determine target connection URL based on CLI flags and settings."""
    if explicit_url:
        return explicit_url
    if use_postgres:
        if not settings.TEST_DATABASE_URL:
            print("Error: TEST_DATABASE_URL is not configured in .env or environment.", file=sys.stderr)
            sys.exit(1)
        return settings.TEST_DATABASE_URL
    return settings.DATABASE_URL


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed AMR Sentinel development database safely.")
    parser.add_argument(
        "--postgres",
        action="store_true",
        help="Target the local PostgreSQL test database configured in TEST_DATABASE_URL.",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=None,
        help="Specify an explicit database connection URL to seed.",
    )
    args = parser.parse_args()

    try:
        admin_password, director_password = get_required_dev_passwords()
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    target_url = resolve_target_url(args.postgres, args.database_url)
    asyncio.run(seed_development_environment(target_url, admin_password, director_password))


if __name__ == "__main__":
    main()
