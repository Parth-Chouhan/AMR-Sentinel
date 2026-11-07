"""
app/schemas/ast.py
==================
Pydantic schemas for AST observation ingestion, responses, and monthly rollups.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field

from app.models.ast import DatePrecision, IngestionJobStatus, RawPhenotype
from app.schemas.reference import AntibioticResponse, OrganismResponse


class ASTObservationInput(BaseModel):
    """Input payload for a single AST observation record."""
    laboratory_code: Optional[str] = Field(default=None, max_length=50)
    laboratory_id: Optional[uuid.UUID] = None
    isolate_id: Optional[str] = Field(default=None, max_length=100)
    organism: str = Field(..., min_length=2, max_length=255)
    antibiotic: str = Field(..., min_length=1, max_length=100)
    collection_date: str = Field(..., max_length=50, description="Date string: YYYY-MM-DD, YYYY-MM, or YYYY")
    collection_date_precision: Optional[str] = Field(default=None, max_length=20, description="DAY, YEAR_MONTH, or YEAR")
    test_date: Optional[str] = Field(default=None, max_length=50)
    measurement_sign: Optional[str] = Field(default=None, max_length=5)
    mic_value_mg_l: Optional[float] = Field(default=None, description="MIC in mg/L (broth/agar dilution only)")
    disk_zone_diameter_mm: Optional[float] = Field(default=None, description="Zone diameter in mm (disk diffusion only)")
    raw_phenotype: str = Field(..., max_length=50, description="SUSCEPTIBLE, INTERMEDIATE, RESISTANT, or NOT_DEFINED")
    testing_method: Optional[str] = Field(default=None, max_length=100)
    testing_standard: Optional[str] = Field(default=None, max_length=100)
    standard_version: Optional[str] = Field(default=None, max_length=50)
    vendor: Optional[str] = Field(default=None, max_length=100)
    source_record_id: Optional[str] = Field(default=None, max_length=100)
    source_dataset: Optional[str] = Field(default="BATCH_UPLOAD", max_length=100)


class RowValidationFeedback(BaseModel):
    """Validation report item for an individual record in a batch/CSV."""
    row_index: int
    status: str  # ACCEPTED or REJECTED
    isolate_id: Optional[str] = None
    source_record_id: Optional[str] = None
    field: Optional[str] = None
    rejection_reason: Optional[str] = None


class ASTObservationResponse(BaseModel):
    """Output representation of an ingested AST observation."""
    id: uuid.UUID
    laboratory_id: uuid.UUID
    organism_id: uuid.UUID
    antibiotic_id: uuid.UUID
    testing_method_id: Optional[uuid.UUID] = None
    testing_standard_id: Optional[uuid.UUID] = None
    ingestion_job_id: Optional[uuid.UUID] = None
    isolate_identifier: Optional[str] = None
    specimen_type: Optional[str] = None
    collection_date: date
    collection_date_precision: str
    ast_test_date: Optional[date] = None
    measurement_sign: Optional[str] = None
    mic_value_mg_l: Optional[float] = None
    disk_zone_diameter_mm: Optional[float] = None
    raw_phenotype: str
    is_interpretable: bool
    is_resistant: bool
    is_epidemiological_duplicate: bool
    vendor: Optional[str] = None
    standard_version: Optional[str] = None
    source_dataset: str
    source_record_id: Optional[str] = None
    created_at: datetime

    organism: Optional[OrganismResponse] = None
    antibiotic: Optional[AntibioticResponse] = None

    model_config = ConfigDict(from_attributes=True)


class ASTBatchUploadRequest(BaseModel):
    """Batch ingestion request containing multiple AST observations."""
    laboratory_id: Optional[uuid.UUID] = None
    observations: List[ASTObservationInput] = Field(..., max_length=5000)


class ASTIngestionJobResponse(BaseModel):
    """Summary of an AST batch upload or CSV ingestion job."""
    id: uuid.UUID
    laboratory_id: uuid.UUID
    status: str
    source_filename: str
    source_format: str
    total_rows: int
    accepted_rows: int
    rejected_rows: int
    validation_errors: Optional[List[RowValidationFeedback]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MonthlyASTAggregateResponse(BaseModel):
    """Aggregated monthly surveillance summary."""
    id: uuid.UUID
    laboratory_id: uuid.UUID
    organism_id: uuid.UUID
    antibiotic_id: uuid.UUID
    year_month: str
    month_index: int
    n_tested: int
    n_resistant: int
    n_intermediate: int
    n_susceptible: int
    n_not_defined: int
    n_excluded: int
    raw_resistance_proportion: float
    is_sparse_month: bool
    is_missing_month: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MonthlyAggregationRequest(BaseModel):
    """Request payload to trigger monthly aggregation calculation."""
    laboratory_id: uuid.UUID
    organism_id: Optional[uuid.UUID] = None
    antibiotic_id: Optional[uuid.UUID] = None
    start_year_month: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    end_year_month: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}$")
