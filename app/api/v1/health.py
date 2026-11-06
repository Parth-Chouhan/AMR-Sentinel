"""
app/api/v1/health.py
====================
Health check endpoint verifying system responsiveness and database connectivity.
Safe against credential or stack trace leakage on failure.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db

router = APIRouter()


@router.get("/health", summary="System Health and Readiness Probe")
async def health_check(
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Check application health status and database connectivity.
    Returns 200 OK if the database responds, 503 Service Unavailable if disconnected.
    Never exposes credentials or internal exception strings.
    """
    try:
        # Perform lightweight database ping
        await db.execute(text("SELECT 1"))
        db_status = "connected"
        overall_status = "healthy"
        status_code = status.HTTP_200_OK
    except Exception:
        db_status = "disconnected"
        overall_status = "unhealthy"
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    response.status_code = status_code
    return {
        "status": overall_status,
        "version": settings.PROJECT_VERSION,
        "database": db_status,
    }
