"""
app/api/v1/router.py
====================
Consolidated API v1 router.
"""

from fastapi import APIRouter

from app.api.v1.alerts import router as alerts_router
from app.api.v1.ast import router as ast_router
from app.api.v1.auth import router as auth_router
from app.api.v1.baselines import router as baselines_router
from app.api.v1.detection import router as detection_router
from app.api.v1.health import router as health_router
from app.api.v1.laboratories import router as laboratories_router
from app.api.v1.references import router as references_router
from app.api.v1.users import router as users_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router, tags=["Health"])
api_v1_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(users_router, prefix="/users", tags=["Users"])
api_v1_router.include_router(laboratories_router, prefix="/laboratories", tags=["Laboratories"])
api_v1_router.include_router(references_router, prefix="/references", tags=["References"])
api_v1_router.include_router(ast_router, prefix="/ast", tags=["AST Ingestion & Surveillance"])
api_v1_router.include_router(baselines_router, prefix="/baselines", tags=["Baseline Assessments"])
api_v1_router.include_router(detection_router, prefix="/detection", tags=["CUSUM Surveillance"])
api_v1_router.include_router(alerts_router, prefix="/alerts", tags=["Surveillance Alerts"])
