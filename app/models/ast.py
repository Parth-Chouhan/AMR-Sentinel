"""
app/models/ast.py
=================
SQLAlchemy ORM models for AST transactional observations, batch ingestion jobs,
and monthly surveillance aggregates.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional, TYPE_CHECKING
import uuid
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.laboratory import Laboratory
    from app.models.user import User
    from app.models.reference import Organism, Antibiotic, TestingMethod, TestingStandard


class DatePrecision(str, Enum):
    """Collection date precision levels."""
    DAY = "DAY"
    YEAR_MONTH = "YEAR_MONTH"
    YEAR = "YEAR"


class RawPhenotype(str, Enum):
    """Standard raw susceptibility phenotypes."""
    SUSCEPTIBLE = "SUSCEPTIBLE"
    INTERMEDIATE = "INTERMEDIATE"
    RESISTANT = "RESISTANT"
    NOT_DEFINED = "NOT_DEFINED"


class IngestionJobStatus(str, Enum):
    """Status lifecycle of an AST batch ingestion job."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ASTIngestionJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Audit and tracking record for a batch or uploaded file of AST observations."""

    __tablename__ = "ast_ingestion_jobs"

    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=IngestionJobStatus.PENDING.value,
        index=True,
    )
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_format: Mapped[str] = mapped_column(String(20), nullable=False, default="CSV")
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accepted_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_errors: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory")
    created_by_user: Mapped[Optional["User"]] = relationship("User")
    observations: Mapped[List["ASTObservation"]] = relationship(
        "ASTObservation",
        back_populates="ingestion_job",
        cascade="all, delete-orphan",
    )


class ASTObservation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Granular isolate-level antimicrobial susceptibility test observation.
    Preserves quantitative measurements in strictly separated typed columns,
    raw phenotypes, and provenance tracking.
    """

    __tablename__ = "ast_observations"
    __table_args__ = (
        CheckConstraint(
            "mic_value_mg_l IS NULL OR mic_value_mg_l > 0",
            name="chk_ast_mic_positive",
        ),
        CheckConstraint(
            "disk_zone_diameter_mm IS NULL OR disk_zone_diameter_mm >= 6",
            name="chk_ast_disk_min_6",
        ),
        Index("idx_ast_lab_date", "laboratory_id", "collection_date"),
        Index("idx_ast_lab_bug_drug", "laboratory_id", "organism_id", "antibiotic_id", "collection_date"),
        Index("idx_ast_isolate", "laboratory_id", "isolate_identifier"),
    )

    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organism_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organisms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    antibiotic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("antibiotics.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    testing_method_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("testing_methods.id", ondelete="SET NULL"),
        nullable=True,
    )
    testing_standard_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("testing_standards.id", ondelete="SET NULL"),
        nullable=True,
    )
    ingestion_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ast_ingestion_jobs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Microbiological metadata & identifiers
    isolate_identifier: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    specimen_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    collection_date: Mapped[date] = mapped_column(Date, nullable=False)
    collection_date_precision: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=DatePrecision.DAY.value,
    )
    ast_test_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Strictly separate quantitative measurements
    measurement_sign: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    mic_value_mg_l: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    disk_zone_diameter_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Qualitative raw phenotype
    raw_phenotype: Mapped[str] = mapped_column(String(20), nullable=False)
    is_interpretable: Mapped[bool] = mapped_column(Boolean, nullable=False)
    is_resistant: Mapped[bool] = mapped_column(Boolean, nullable=False)

    # Provenance, deduplication, and vendor metadata
    is_epidemiological_duplicate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    vendor: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    standard_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    source_dataset: Mapped[str] = mapped_column(String(100), nullable=False, default="CSV_UPLOAD")
    source_record_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="observations")
    organism: Mapped["Organism"] = relationship("Organism", back_populates="observations")
    antibiotic: Mapped["Antibiotic"] = relationship("Antibiotic", back_populates="observations")
    testing_method: Mapped[Optional["TestingMethod"]] = relationship("TestingMethod", back_populates="observations")
    testing_standard: Mapped[Optional["TestingStandard"]] = relationship("TestingStandard", back_populates="observations")
    ingestion_job: Mapped[Optional["ASTIngestionJob"]] = relationship("ASTIngestionJob", back_populates="observations")

    def __repr__(self) -> str:
        return f"<ASTObservation(id={self.id}, lab={self.laboratory_id}, bug={self.organism_id}, abx={self.antibiotic_id}, pheno={self.raw_phenotype})>"


class MonthlyASTAggregate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Pre-aggregated monthly surveillance rollup per laboratory, organism, and antibiotic.
    Directly consumed by CUSUM and baseline integrity sequential monitoring engines.
    """

    __tablename__ = "monthly_ast_aggregates"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "organism_id", "antibiotic_id", "year_month", name="uq_lab_bug_drug_month"),
        Index("idx_aggregates_lookup", "laboratory_id", "organism_id", "antibiotic_id", "month_index"),
    )

    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organism_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organisms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    antibiotic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("antibiotics.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    year_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    month_index: Mapped[int] = mapped_column(Integer, nullable=False)   # Continuous index t (1, 2, ...)

    n_tested: Mapped[int] = mapped_column(Integer, nullable=False)       # Interpretable isolates (S + I + R)
    n_resistant: Mapped[int] = mapped_column(Integer, nullable=False)    # R
    n_intermediate: Mapped[int] = mapped_column(Integer, nullable=False) # I
    n_susceptible: Mapped[int] = mapped_column(Integer, nullable=False)  # S
    n_not_defined: Mapped[int] = mapped_column(Integer, nullable=False, default=0) # Uninterpretable
    n_excluded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)    # Excluded (e.g. year-only)

    raw_resistance_proportion: Mapped[float] = mapped_column(Float, nullable=False) # r_t / n_t
    is_sparse_month: Mapped[bool] = mapped_column(Boolean, nullable=False)          # n_t < 10
    is_missing_month: Mapped[bool] = mapped_column(Boolean, nullable=False)         # n_t == 0

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="monthly_aggregates")
    organism: Mapped["Organism"] = relationship("Organism", back_populates="monthly_aggregates")
    antibiotic: Mapped["Antibiotic"] = relationship("Antibiotic", back_populates="monthly_aggregates")

    def __repr__(self) -> str:
        return f"<MonthlyASTAggregate(lab={self.laboratory_id}, month={self.year_month}, tested={self.n_tested}, res={self.n_resistant})>"
