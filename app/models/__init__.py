"""
app/models/__init__.py
======================
ORM models package exports.
All models are imported here so Base.metadata is fully populated
for Alembic migrations and application runtime.
"""

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.models.laboratory import Laboratory, FacilityType
from app.models.membership import LaboratoryMembership, LaboratoryPermission
from app.models.reference import (
    Organism,
    Antibiotic,
    TestingMethod,
    MethodType,
    TestingStandard,
    StandardOrganization,
)
from app.models.ast import (
    DatePrecision,
    RawPhenotype,
    IngestionJobStatus,
    ASTIngestionJob,
    ASTObservation,
    MonthlyASTAggregate,
)
from app.models.surveillance import (
    AlertStatus,
    BaselineAssessment,
    BaselineEligibilityStatus,
    DetectionRun,
    SurveillanceAlert,
)

__all__ = [
    "Base",
    "TimestampMixin",
    "UUIDPrimaryKeyMixin",
    "Organization",
    "User",
    "UserRole",
    "Laboratory",
    "FacilityType",
    "LaboratoryMembership",
    "LaboratoryPermission",
    "Organism",
    "Antibiotic",
    "TestingMethod",
    "MethodType",
    "TestingStandard",
    "StandardOrganization",
    "DatePrecision",
    "RawPhenotype",
    "IngestionJobStatus",
    "ASTIngestionJob",
    "ASTObservation",
    "MonthlyASTAggregate",
    "BaselineEligibilityStatus",
    "AlertStatus",
    "BaselineAssessment",
    "DetectionRun",
    "SurveillanceAlert",
]
