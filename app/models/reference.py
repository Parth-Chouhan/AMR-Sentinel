"""
app/models/reference.py
=======================
Standardized microbiology dictionaries: organisms, antibiotics,
testing methods, and clinical breakpoint standards.
"""

from enum import Enum
from typing import List, Optional, TYPE_CHECKING
import uuid
from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.ast import ASTObservation, MonthlyASTAggregate


class MethodType(str, Enum):
    BROTH_MICRODILUTION = "BROTH_MICRODILUTION"
    DISK_DIFFUSION = "DISK_DIFFUSION"
    AGAR_DILUTION = "AGAR_DILUTION"
    GRADIENT_STRIP = "GRADIENT_STRIP"
    AUTOMATED_INSTRUMENT = "AUTOMATED_INSTRUMENT"
    OTHER = "OTHER"


class StandardOrganization(str, Enum):
    CLSI = "CLSI"
    EUCAST = "EUCAST"
    FDA = "FDA"
    NATIONAL = "NATIONAL"
    OTHER = "OTHER"


class Organism(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Standardized bacterial species and lineage taxonomic dictionary."""

    __tablename__ = "organisms"

    tax_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    organism_group: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    scientific_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    genus: Mapped[str] = mapped_column(String(100), nullable=False)
    species: Mapped[str] = mapped_column(String(100), nullable=False)
    subspecies_or_serotype: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationships
    observations: Mapped[List["ASTObservation"]] = relationship(
        "ASTObservation",
        back_populates="organism",
    )
    monthly_aggregates: Mapped[List["MonthlyASTAggregate"]] = relationship(
        "MonthlyASTAggregate",
        back_populates="organism",
    )

    def __repr__(self) -> str:
        return f"<Organism(id={self.id}, name={self.scientific_name})>"


class Antibiotic(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Standardized antimicrobial agents and drug class dictionary."""

    __tablename__ = "antibiotics"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    drug_class: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    atc_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)

    # Relationships
    observations: Mapped[List["ASTObservation"]] = relationship(
        "ASTObservation",
        back_populates="antibiotic",
    )
    monthly_aggregates: Mapped[List["MonthlyASTAggregate"]] = relationship(
        "MonthlyASTAggregate",
        back_populates="antibiotic",
    )

    def __repr__(self) -> str:
        return f"<Antibiotic(id={self.id}, code={self.code}, name={self.name})>"


class TestingMethod(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Standardized catalog of AST methods and automated testing platforms."""

    __test__ = False
    __tablename__ = "testing_methods"

    method_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=MethodType.BROTH_MICRODILUTION.value,
    )
    platform_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationships
    observations: Mapped[List["ASTObservation"]] = relationship(
        "ASTObservation",
        back_populates="testing_method",
    )

    def __repr__(self) -> str:
        return f"<TestingMethod(id={self.id}, platform={self.platform_name}, type={self.method_type})>"


class TestingStandard(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Standardized clinical breakpoint interpretation standard and version catalog."""

    __test__ = False
    __tablename__ = "testing_standards"
    __table_args__ = (
        UniqueConstraint("standard_organization", "edition_version", name="uq_std_org_version"),
    )

    standard_organization: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=StandardOrganization.CLSI.value,
        index=True,
    )
    edition_version: Mapped[str] = mapped_column(String(50), nullable=False)
    publication_year: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    observations: Mapped[List["ASTObservation"]] = relationship(
        "ASTObservation",
        back_populates="testing_standard",
    )

    def __repr__(self) -> str:
        return f"<TestingStandard(id={self.id}, org={self.standard_organization}, version={self.edition_version})>"
