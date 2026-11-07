"""
app/models/surveillance.py
==========================
SQLAlchemy ORM models for statistical baseline integrity assessments,
prospective CUSUM surveillance detection runs, and actionable surveillance alerts.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, TYPE_CHECKING
import uuid
from sqlalchemy import (
    Boolean,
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
    from app.models.reference import Organism, Antibiotic
    from app.models.user import User


class BaselineEligibilityStatus(str, Enum):
    """Integrity eligibility classification matching research engine."""
    ACCEPTED = "ACCEPTED"
    REVIEW = "REVIEW"
    REJECTED = "REJECTED"


class AlertStatus(str, Enum):
    """Lifecycle states for early-warning surveillance alerts."""
    NEW = "NEW"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    UNDER_INVESTIGATION = "UNDER_INVESTIGATION"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"


class BaselineAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Persisted historical baseline integrity assessment (Phase I).
    Evaluated by BaselineIntegrityEngine to qualify streams for sequential monitoring.
    """

    __tablename__ = "baseline_assessments"
    __table_args__ = (
        Index("idx_baselines_lab_target", "laboratory_id", "organism_id", "antibiotic_id", "created_at"),
        Index("idx_baselines_status", "integrity_status"),
        Index("idx_baselines_calib_window", "laboratory_id", "organism_id", "antibiotic_id", "calibration_start_month", "calibration_end_month"),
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

    # Calibration window parameters
    calibration_start_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    calibration_end_month: Mapped[str] = mapped_column(String(7), nullable=False)    # YYYY-MM
    calibration_months_count: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    valid_observations_count: Mapped[int] = mapped_column(Integer, nullable=False)
    missing_observations_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_tested: Mapped[int] = mapped_column(Integer, nullable=False)
    total_resistant: Mapped[int] = mapped_column(Integer, nullable=False)

    # Statistical estimates and Wilson score confidence interval
    baseline_probability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ci_lower_95: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ci_upper_95: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Integrity decision and statistical test outcomes
    integrity_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=BaselineEligibilityStatus.REJECTED.value,
        index=True,
    )
    assessment_reasons: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trend_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    trend_p_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    changepoint_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    changepoint_p_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    trend_details: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    changepoint_details: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)

    # Auditable Review & Override Controls
    is_override_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    override_approved_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    override_justification: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    override_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_research_override: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0.0-binomial-cusum")

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory")
    organism: Mapped["Organism"] = relationship("Organism")
    antibiotic: Mapped["Antibiotic"] = relationship("Antibiotic")
    override_approved_by_user: Mapped[Optional["User"]] = relationship("User")
    detection_runs: Mapped[List["DetectionRun"]] = relationship(
        "DetectionRun",
        back_populates="baseline_assessment",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<BaselineAssessment(id={self.id}, lab={self.laboratory_id}, status={self.integrity_status}, p0={self.baseline_probability})>"


class DetectionRun(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Prospective sequential surveillance detection run (Phase II).
    Executes CUSUM monitoring against an eligible baseline assessment.
    """

    __tablename__ = "detection_runs"
    __table_args__ = (
        Index("idx_detection_runs_lab", "laboratory_id", "executed_at"),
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
    baseline_assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("baseline_assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    monitoring_start_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    monitoring_end_month: Mapped[str] = mapped_column(String(7), nullable=False)    # YYYY-MM
    execution_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    detector_name: Mapped[str] = mapped_column(String(50), nullable=False, default="BinomialLikelihoodRatioCUSUM")
    delta_parameter: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    h_threshold_parameter: Mapped[float] = mapped_column(Float, nullable=False, default=8.0)
    scored_months_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_alerts_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    run_status: Mapped[str] = mapped_column(String(20), nullable=False, default="COMPLETED")

    executed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory")
    organism: Mapped["Organism"] = relationship("Organism")
    antibiotic: Mapped["Antibiotic"] = relationship("Antibiotic")
    baseline_assessment: Mapped["BaselineAssessment"] = relationship("BaselineAssessment", back_populates="detection_runs")
    executed_by_user: Mapped[Optional["User"]] = relationship("User")
    alerts: Mapped[List["SurveillanceAlert"]] = relationship(
        "SurveillanceAlert",
        back_populates="detection_run",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<DetectionRun(id={self.id}, lab={self.laboratory_id}, scored={self.scored_months_count}, alerts={self.total_alerts_count})>"


class SurveillanceAlert(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Actionable surveillance alarm raised when CUSUM evidence accumulation crosses decision threshold (S_t >= h).
    """

    __tablename__ = "surveillance_alerts"
    __table_args__ = (
        Index("idx_alerts_lab_status", "laboratory_id", "alert_status"),
        Index("idx_alerts_month", "alert_month"),
        Index("idx_alerts_stream_month", "laboratory_id", "organism_id", "antibiotic_id", "alert_month"),
    )

    detection_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("detection_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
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

    alert_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    month_index: Mapped[int] = mapped_column(Integer, nullable=False)
    cusum_score: Mapped[float] = mapped_column(Float, nullable=False)
    decision_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=8.0)
    observed_n_tested: Mapped[int] = mapped_column(Integer, nullable=False)
    observed_n_resistant: Mapped[int] = mapped_column(Integer, nullable=False)
    observed_proportion: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_probability: Mapped[float] = mapped_column(Float, nullable=False)
    delta_parameter: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)

    # Auditable Alert Lifecycle
    alert_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=AlertStatus.NEW.value,
        index=True,
    )
    investigation_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dismissal_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    acknowledged_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    detection_run: Mapped["DetectionRun"] = relationship("DetectionRun", back_populates="alerts")
    laboratory: Mapped["Laboratory"] = relationship("Laboratory")
    organism: Mapped["Organism"] = relationship("Organism")
    antibiotic: Mapped["Antibiotic"] = relationship("Antibiotic")
    acknowledged_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[acknowledged_by_user_id])
    resolved_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[resolved_by_user_id])

    def __repr__(self) -> str:
        return f"<SurveillanceAlert(id={self.id}, lab={self.laboratory_id}, month={self.alert_month}, S_t={self.cusum_score:.2f}, status={self.alert_status})>"

