"""
app/models/laboratory.py
========================
Laboratory ORM model representing diagnostic microbiology testing facilities.
"""

from typing import List, Optional, TYPE_CHECKING
import uuid
from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.membership import LaboratoryMembership
    from app.models.ast import ASTObservation, MonthlyASTAggregate


class FacilityType(str):
    HOSPITAL_CLINICAL = "HOSPITAL_CLINICAL"
    REFERENCE_LAB = "REFERENCE_LAB"
    COMMUNITY_CLINIC = "COMMUNITY_CLINIC"
    RESEARCH = "RESEARCH"


class Laboratory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Diagnostic microbiology testing facility where AST is performed.
    Maintains facility-specific longitudinal surveillance streams.
    """

    __tablename__ = "laboratories"
    __table_args__ = (
        UniqueConstraint("organization_id", "lab_code", name="uq_lab_org_code"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lab_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    facility_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="HOSPITAL_CLINICAL",
    )
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    subregion: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="laboratories")
    memberships: Mapped[List["LaboratoryMembership"]] = relationship(
        "LaboratoryMembership",
        back_populates="laboratory",
        cascade="all, delete-orphan",
    )
    observations: Mapped[List["ASTObservation"]] = relationship(
        "ASTObservation",
        back_populates="laboratory",
        cascade="all, delete-orphan",
    )
    monthly_aggregates: Mapped[List["MonthlyASTAggregate"]] = relationship(
        "MonthlyASTAggregate",
        back_populates="laboratory",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Laboratory(id={self.id}, code={self.lab_code}, name={self.name})>"

