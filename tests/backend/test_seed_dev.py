"""
tests/backend/test_seed_dev.py
==============================
Tests for scripts/seed_dev.py security, idempotency, and credential handling.
"""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.user import User, UserRole
from app.services.auth_service import authenticate_user
from scripts.seed_dev import (
    get_required_dev_passwords,
    get_safe_target_info,
    seed_development_environment,
)


def test_get_required_dev_passwords_missing(monkeypatch):
    """Missing or empty environment variables must raise ValueError before DB writes."""
    monkeypatch.delenv("AMR_DEV_ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("AMR_DEV_DIRECTOR_PASSWORD", raising=False)

    with pytest.raises(ValueError, match="AMR_DEV_ADMIN_PASSWORD, AMR_DEV_DIRECTOR_PASSWORD"):
        get_required_dev_passwords()

    monkeypatch.setenv("AMR_DEV_ADMIN_PASSWORD", "   ")
    monkeypatch.setenv("AMR_DEV_DIRECTOR_PASSWORD", "valid_dir_pass")
    with pytest.raises(ValueError, match="AMR_DEV_ADMIN_PASSWORD"):
        get_required_dev_passwords()


def test_get_required_dev_passwords_valid(monkeypatch):
    """Valid environment variables are returned cleanly."""
    monkeypatch.setenv("AMR_DEV_ADMIN_PASSWORD", "test_admin_secret_123")
    monkeypatch.setenv("AMR_DEV_DIRECTOR_PASSWORD", "test_dir_secret_456")

    admin_pw, dir_pw = get_required_dev_passwords()
    assert admin_pw == "test_admin_secret_123"
    assert dir_pw == "test_dir_secret_456"


def test_get_safe_target_info_masks_credentials():
    """Database URLs must never expose username or password in logs."""
    url = "postgresql+asyncpg://secret_user:super_secret_pw@db.example.com:5432/amr_sentinel"
    info = get_safe_target_info(url)
    assert "secret_user" not in info
    assert "super_secret_pw" not in info
    assert "db.example.com:5432" in info
    assert "amr_sentinel" in info


@pytest.mark.asyncio
async def test_seed_dev_idempotent_and_preserves_existing_passwords(tmp_path):
    """
    Seeding creates accounts on first run, and rerunning does not overwrite
    existing passwords, roles, or account details.
    """
    db_file = tmp_path / "test_seed.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"

    # Create schema
    engine = create_async_engine(db_url, connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()

    # First run: seed with initial passwords
    await seed_development_environment(
        target_url=db_url,
        admin_password="initial_admin_pw_123",
        director_password="initial_dir_pw_123",
    )

    # Second run: rerun with different passwords — existing passwords MUST be preserved
    await seed_development_environment(
        target_url=db_url,
        admin_password="new_attempted_admin_pw",
        director_password="new_attempted_dir_pw",
    )

    # Verify original passwords still authenticate and roles are intact
    verify_engine = create_async_engine(db_url, connect_args={"check_same_thread": False})
    session_factory = async_sessionmaker(bind=verify_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        admin_auth = await authenticate_user(session, "admin@sentinel.org", "initial_admin_pw_123")
        assert admin_auth is not None
        assert admin_auth.role == UserRole.GLOBAL_ADMIN.value

        # Attempted overwrite password must NOT work
        admin_bad = await authenticate_user(session, "admin@sentinel.org", "new_attempted_admin_pw")
        assert admin_bad is None

        dir_auth = await authenticate_user(session, "director@sentinel.org", "initial_dir_pw_123")
        assert dir_auth is not None
        assert dir_auth.role == UserRole.LAB_DIRECTOR.value

        # Verify only 2 users exist (no duplicates)
        res = await session.execute(select(User))
        assert len(res.scalars().all()) == 2

    await verify_engine.dispose()

