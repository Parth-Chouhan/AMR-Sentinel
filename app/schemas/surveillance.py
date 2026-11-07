"""
app/schemas/surveillance.py
===========================
Pydantic schemas for baseline assessments, prospective CUSUM surveillance runs,
and early-warning surveillance alerts.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field

from app.models.surveillance import AlertStatus, BaselineEligibilityStatus
from app.schemas.laboratory import LaboratoryResponse
from app.schemas.reference import AntibioticResponse, OrganismResponse


class BaselineAssessmentRequest(BaseModel):
    """Request payload to initiate historical baseline integrity screening."""
    laboratory_id: uuid.UUID
    organism_id: uuid.UUID
    antibiotic_id: uuid.UUID
    calibration_start_month: Optional[str] = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}$",
        description="Optional start month YYYY-MM for 12-month calibration window.",
    )
    force_reassess: bool = Field(
        default=False,
        description="Force re-computation of baseline assessment even if existing assessment is present.",
    )


class BaselineOverrideRequest(BaseModel):
    """Request payload for authorized epidemiological review override of a REVIEW baseline."""
    justification: str = Field(..., min_length=10, max_length=2000, description="Formal epidemiological justification for review override.")
    is_research_override: bool = Field(default=True, description="Explicit flag indicating research override mode.")


class BaselineAssessmentResponse(BaseModel):
    """Full detail of historical baseline integrity evaluation outcome."""
    id: uuid.UUID
    laboratory_id: uuid.UUID
    organism_id: uuid.UUID
    antibiotic_id: uuid.UUID
    calibration_start_month: str
    calibration_end_month: str
    calibration_months_count: int
    valid_observations_count: int
    missing_observations_count: int
    total_tested: int
    total_resistant: int
    baseline_probability: Optional[float] = None
    ci_lower_95: Optional[float] = None
    ci_upper_95: Optional[float] = None
    integrity_status: str
    assessment_reasons: Optional[List[str]] = None
    explanation: Optional[str] = None
    trend_detected: bool
    trend_p_value: Optional[float] = None
    changepoint_detected: bool
    changepoint_p_value: Optional[float] = None
    is_override_approved: bool
    override_approved_by_user_id: Optional[uuid.UUID] = None
    override_justification: Optional[str] = None
    override_timestamp: Optional[datetime] = None
    is_research_override: bool
    algorithm_version: str
    created_at: datetime

    laboratory: Optional[LaboratoryResponse] = None
    organism: Optional[OrganismResponse] = None
    antibiotic: Optional[AntibioticResponse] = None

    model_config = ConfigDict(from_attributes=True)


class DetectionRunRequest(BaseModel):
    """Request payload to execute sequential CUSUM surveillance monitoring."""
    baseline_assessment_id: uuid.UUID
    monitoring_start_month: Optional[str] = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}$",
        description="Optional prospective start month YYYY-MM (must be strictly after calibration window).",
    )
    monitoring_end_month: Optional[str] = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}$",
        description="Optional prospective end month YYYY-MM.",
    )
    delta: float = Field(default=0.10, gt=0.0, lt=1.0, description="Target absolute resistance increase (default 0.10).")
    h: float = Field(default=8.0, gt=0.0, description="Alarm decision threshold (default 8.0).")


class DetectionRunResponse(BaseModel):
    """Summary of a prospective CUSUM surveillance detection execution."""
    id: uuid.UUID
    laboratory_id: uuid.UUID
    organism_id: uuid.UUID
    antibiotic_id: uuid.UUID
    baseline_assessment_id: uuid.UUID
    monitoring_start_month: str
    monitoring_end_month: str
    detector_name: str
    delta_parameter: float
    h_threshold_parameter: float
    scored_months_count: int
    total_alerts_count: int
    run_status: str
    executed_at: datetime

    laboratory: Optional[LaboratoryResponse] = None
    organism: Optional[OrganismResponse] = None
    antibiotic: Optional[AntibioticResponse] = None

    model_config = ConfigDict(from_attributes=True)


class SurveillanceAlertResponse(BaseModel):
    """Representation of an actionable early-warning surveillance alert."""
    id: uuid.UUID
    detection_run_id: uuid.UUID
    laboratory_id: uuid.UUID
    organism_id: uuid.UUID
    antibiotic_id: uuid.UUID
    alert_month: str
    month_index: int
    cusum_score: float
    decision_threshold: float
    observed_n_tested: int
    observed_n_resistant: int
    observed_proportion: float
    baseline_probability: float
    delta_parameter: float
    alert_status: str
    investigation_notes: Optional[str] = None
    dismissal_reason: Optional[str] = None
    acknowledged_by_user_id: Optional[uuid.UUID] = None
    acknowledged_at: Optional[datetime] = None
    resolved_by_user_id: Optional[uuid.UUID] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    laboratory: Optional[LaboratoryResponse] = None
    organism: Optional[OrganismResponse] = None
    antibiotic: Optional[AntibioticResponse] = None

    model_config = ConfigDict(from_attributes=True)


class AlertStatusUpdateRequest(BaseModel):
    """Request payload to update the lifecycle status of an alert."""
    status: AlertStatus
    investigation_notes: Optional[str] = Field(default=None, max_length=2000, description="Notes documenting epidemiological investigation.")
    dismissal_reason: Optional[str] = Field(default=None, max_length=1000, description="Mandatory rationale if status is DISMISSED.")

