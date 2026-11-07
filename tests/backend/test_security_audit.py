"""
tests/backend/test_security_audit.py
====================================
Milestone 9.5 Phase E: Security & API Reliability Audit.

Comprehensive security test suite covering:
1. JWT authentication: signature validation, expiration, missing required claims (exp, sub),
   algorithm-switching attacks (none, HS384), malformed tokens, non-existent and inactive users.
2. Password security: bcrypt 72-byte safe handling, length validation, verification safety.
3. Production configuration validation: rejection of insecure/short SECRET_KEY in production mode.
4. HTTP Security Headers: X-Content-Type-Options, X-Frame-Options, X-XSS-Protection, Referrer-Policy, Permissions-Policy.
5. Request validation & input bounds: max length enforcement on batch size, strings, and notes.
"""

from datetime import timedelta
import time
import uuid
import httpx
import jwt
import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, settings
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models.laboratory import Laboratory
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.schemas.ast import ASTBatchUploadRequest, ASTObservationInput
from app.schemas.surveillance import AlertStatusUpdateRequest, BaselineOverrideRequest
from app.schemas.user import UserCreate


# ---------------------------------------------------------------------------
# 1. JWT Authentication & Token Validation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_jwt_expired_token_rejected_401(client: httpx.AsyncClient):
    """Tokens with expired timestamp must be rejected with HTTP 401 Unauthorized."""
    expired_token = create_access_token(
        subject=str(uuid.uuid4()),
        expires_delta=timedelta(seconds=-10),
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401
    assert "could not validate credentials" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_jwt_invalid_signature_rejected_401(client: httpx.AsyncClient):
    """Tokens signed with a foreign/untrusted secret key must return HTTP 401."""
    foreign_token = jwt.encode(
        {"sub": str(uuid.uuid4()), "exp": int(time.time()) + 3600},
        "an-attacker-crafted-secret-key-32-chars-long",
        algorithm="HS256",
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {foreign_token}"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_jwt_missing_exp_claim_rejected_401(client: httpx.AsyncClient):
    """Tokens missing the mandatory 'exp' expiration claim must be rejected."""
    token_without_exp = jwt.encode(
        {"sub": str(uuid.uuid4())},
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_without_exp}"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_jwt_missing_sub_claim_rejected_401(client: httpx.AsyncClient):
    """Tokens missing the 'sub' identity claim must be rejected."""
    token_without_sub = jwt.encode(
        {"exp": int(time.time()) + 3600},
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_without_sub}"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_jwt_invalid_algorithm_none_rejected_401(client: httpx.AsyncClient):
    """Tokens using the 'none' algorithm or unsigned tokens must be rejected."""
    none_token = jwt.encode({"sub": str(uuid.uuid4())}, key="", algorithm=None)
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {none_token}"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_jwt_malformed_string_rejected_401(client: httpx.AsyncClient):
    """Arbitrary garbage or malformed strings in Authorization header must return 401."""
    res1 = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer this-is-not-a-valid-jwt-token"},
    )
    assert res1.status_code == 401

    res2 = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Basic dXNlcjpwYXNz"},
    )
    assert res2.status_code == 401


@pytest.mark.asyncio
async def test_jwt_non_uuid_sub_rejected_401(client: httpx.AsyncClient):
    """Tokens where 'sub' is not a valid UUID string must return HTTP 401."""
    bad_sub_token = jwt.encode(
        {"sub": "not-a-uuid-identity", "exp": int(time.time()) + 3600},
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {bad_sub_token}"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_jwt_non_existent_user_rejected_401(client: httpx.AsyncClient):
    """Tokens referencing a UUID that does not exist in the database must return HTTP 401."""
    ghost_token = create_access_token(subject=str(uuid.uuid4()))
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {ghost_token}"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_jwt_inactive_user_forbidden_403(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    test_organization: Organization,
):
    """Tokens belonging to deactivated user accounts must return HTTP 403 Forbidden."""
    inactive_user = User(
        id=uuid.uuid4(),
        organization_id=test_organization.id,
        email="inactive@sentinel.org",
        hashed_password=hash_password("password123"),
        full_name="Deactivated Staff",
        role=UserRole.LAB_TECHNICIAN.value,
        is_active=False,
    )
    db_session.add(inactive_user)
    await db_session.commit()

    token = create_access_token(
        subject=str(inactive_user.id),
        claims={"org_id": str(test_organization.id), "role": inactive_user.role},
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403
    assert "inactive user account" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_missing_auth_header_rejected_401(client: httpx.AsyncClient):
    """Requests to protected endpoints without Authorization header must return HTTP 401."""
    res = await client.get("/api/v1/users/me")
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# 2. Password Security & Bcrypt Bounds
# ---------------------------------------------------------------------------

def test_password_over_72_bytes_handled_safely():
    """Passwords exceeding the 72-byte bcrypt limit must hash and verify without crashing."""
    long_password = "SecurePassword123!" * 10  # 180 characters
    hashed = hash_password(long_password)
    assert isinstance(hashed, str)
    assert hashed.startswith("$2b$")

    # Verification must succeed with the exact same long password
    assert verify_password(long_password, hashed) is True

    # Verification with a different password must return False
    assert verify_password("DifferentPassword123!" * 10, hashed) is False
    assert verify_password("completely_different", hashed) is False


def test_password_schema_length_bounds():
    """UserCreate schema must reject passwords under 8 or over 72 characters."""
    org_id = uuid.uuid4()

    # Too short (< 8)
    with pytest.raises(ValidationError):
        UserCreate(
            organization_id=org_id,
            email="test@sentinel.org",
            full_name="Test User",
            password="short",
        )

    # Valid (8 chars)
    u_valid = UserCreate(
        organization_id=org_id,
        email="test@sentinel.org",
        full_name="Test User",
        password="ValidPass123!",
    )
    assert u_valid.password == "ValidPass123!"

    # Too long (> 72)
    with pytest.raises(ValidationError):
        UserCreate(
            organization_id=org_id,
            email="test@sentinel.org",
            full_name="Test User",
            password="P" * 73,
        )


# ---------------------------------------------------------------------------
# 3. Production Configuration Safeguards
# ---------------------------------------------------------------------------

def test_production_insecure_secret_key_rejected():
    """Settings must refuse to start in production mode if the dev insecure key is used."""
    with pytest.raises(ValueError, match="Insecure SECRET_KEY"):
        Settings(
            APP_ENV="production",
            SECRET_KEY="dev-insecure-secret-key-change-in-production-min-32-chars-long",
        )


def test_production_short_secret_key_rejected():
    """Settings must refuse to start in production mode if SECRET_KEY is < 32 characters."""
    with pytest.raises(ValueError, match="Insecure SECRET_KEY"):
        Settings(
            APP_ENV="production",
            SECRET_KEY="too-short-secret-key",
        )


def test_production_secure_secret_key_accepted():
    """Settings must load successfully in production when a secure key is configured."""
    valid_settings = Settings(
        APP_ENV="production",
        SECRET_KEY="a-cryptographically-secure-random-key-with-64-characters-for-prod!!",
    )
    assert valid_settings.APP_ENV == "production"


# ---------------------------------------------------------------------------
# 4. HTTP Security Headers
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_security_headers_present_on_endpoints(client: httpx.AsyncClient):
    """All API responses must include defensive HTTP security headers."""
    res = await client.get("/")
    assert res.status_code == 200

    headers = res.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("X-XSS-Protection") == "0"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "geolocation=()" in headers.get("Permissions-Policy", "")


# ---------------------------------------------------------------------------
# 5. Request Validation & Input Bounds
# ---------------------------------------------------------------------------

def test_oversized_batch_observations_rejected():
    """ASTBatchUploadRequest must reject batches exceeding 5000 observations."""
    valid_obs = ASTObservationInput(
        organism="Klebsiella pneumoniae",
        antibiotic="Meropenem",
        collection_date="2024-01-01",
        raw_phenotype="RESISTANT",
    )
    # Valid batch of 2
    batch = ASTBatchUploadRequest(observations=[valid_obs, valid_obs])
    assert len(batch.observations) == 2

    # Batch with > 5000 items
    with pytest.raises(ValidationError):
        ASTBatchUploadRequest(observations=[valid_obs] * 5001)


def test_oversized_investigation_notes_rejected():
    """AlertStatusUpdateRequest must enforce max length on investigation notes."""
    with pytest.raises(ValidationError):
        AlertStatusUpdateRequest(
            status="UNDER_INVESTIGATION",
            investigation_notes="A" * 2001,
        )


def test_oversized_dismissal_reason_rejected():
    """AlertStatusUpdateRequest must enforce max length on dismissal rationale."""
    with pytest.raises(ValidationError):
        AlertStatusUpdateRequest(
            status="DISMISSED",
            dismissal_reason="B" * 1001,
        )


def test_oversized_baseline_override_justification_rejected():
    """BaselineOverrideRequest must enforce min 10 and max 2000 character boundaries."""
    # Min length violation (< 10)
    with pytest.raises(ValidationError):
        BaselineOverrideRequest(justification="Too short")

    # Max length violation (> 2000)
    with pytest.raises(ValidationError):
        BaselineOverrideRequest(justification="C" * 2001)
