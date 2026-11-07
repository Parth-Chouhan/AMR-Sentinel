"""
app/api/v1/ast.py
=================
Antimicrobial Susceptibility Testing (AST) data ingestion, inspection,
and monthly surveillance aggregation endpoints.
"""

import json
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.laboratories import verify_laboratory_access
from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.ast import ASTIngestionJob, ASTObservation, MonthlyASTAggregate
from app.models.laboratory import Laboratory
from app.models.user import User
from app.schemas.ast import (
    ASTBatchUploadRequest,
    ASTIngestionJobResponse,
    ASTObservationResponse,
    MonthlyAggregationRequest,
    MonthlyASTAggregateResponse,
)
from app.services.ast_ingestion_service import ASTIngestionService
from app.services.monthly_aggregation_service import MonthlyAggregationService

router = APIRouter()


@router.post(
    "/observations/batch",
    response_model=ASTIngestionJobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest AST Observations via JSON Batch",
)
async def ingest_ast_batch(
    payload: ASTBatchUploadRequest,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ASTIngestionJob:
    """
    Ingest a batch of AST observation records via JSON payload.
    Provides row-level validation feedback for accepted and rejected rows.
    Supports idempotent processing via the Idempotency-Key request header.
    """
    if not payload.laboratory_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="laboratory_id is required in batch upload payload.",
        )

    lab = await verify_laboratory_access(payload.laboratory_id, current_user, db)

    if idempotency_key:
        exist_stmt = select(ASTIngestionJob).where(
            ASTIngestionJob.laboratory_id == lab.id,
            ASTIngestionJob.idempotency_key == idempotency_key,
            ASTIngestionJob.status == "COMPLETED",
        )
        res = await db.execute(exist_stmt)
        existing_job = res.scalar_one_or_none()
        if existing_job:
            return existing_job

    rows = [obs.model_dump() for obs in payload.observations]

    job = await ASTIngestionService.process_batch(
        db=db,
        laboratory=lab,
        rows=rows,
        source_filename="json_batch_payload",
        source_format="JSON",
        user_id=current_user.id,
        idempotency_key=idempotency_key,
    )
    return job


@router.post(
    "/observations/upload",
    response_model=ASTIngestionJobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest AST Observations via CSV/JSON File Upload",
)
async def upload_ast_file(
    file: UploadFile = File(...),
    laboratory_id: uuid.UUID = Form(...),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ASTIngestionJob:
    """
    Upload a CSV or JSON file containing AST observations.
    Validates formatting, ranges, phenotypes, and records row-level feedback.
    Supports idempotent processing via the Idempotency-Key request header.
    """
    lab = await verify_laboratory_access(laboratory_id, current_user, db)

    # Idempotency check: if key is provided and a job already completed, return it
    if idempotency_key:
        exist_stmt = select(ASTIngestionJob).where(
            ASTIngestionJob.laboratory_id == lab.id,
            ASTIngestionJob.idempotency_key == idempotency_key,
            ASTIngestionJob.status == "COMPLETED",
        )
        res = await db.execute(exist_stmt)
        existing_job = res.scalar_one_or_none()
        if existing_job:
            return existing_job

    filename = file.filename or "upload.csv"
    content_bytes = await file.read()
    try:
        content_str = content_bytes.decode("utf-8-sig")  # handle UTF-8 with BOM cleanly
    except UnicodeDecodeError:
        content_str = content_bytes.decode("latin-1")

    if filename.lower().endswith(".json"):
        try:
            parsed = json.loads(content_str)
            if isinstance(parsed, dict) and "observations" in parsed:
                rows = parsed["observations"]
            elif isinstance(parsed, list):
                rows = parsed
            else:
                raise ValueError("JSON file must be a list of records or contain an 'observations' list.")
            source_format = "JSON"
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Malformed JSON file: {str(e)}",
            )
    else:
        # Default to CSV parsing
        try:
            rows = ASTIngestionService.parse_csv_content(content_str)
            source_format = "CSV"
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Malformed CSV file: {str(e)}",
            )

    job = await ASTIngestionService.process_batch(
        db=db,
        laboratory=lab,
        rows=rows,
        source_filename=filename,
        source_format=source_format,
        user_id=current_user.id,
        idempotency_key=idempotency_key,
    )
    return job


@router.get(
    "/observations",
    response_model=List[ASTObservationResponse],
    summary="Query AST Observations",
)
async def list_ast_observations(
    laboratory_id: uuid.UUID = Query(...),
    organism_id: Optional[uuid.UUID] = Query(default=None),
    antibiotic_id: Optional[uuid.UUID] = Query(default=None),
    raw_phenotype: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[ASTObservation]:
    """Query transactional AST observation records for an authorized laboratory."""
    await verify_laboratory_access(laboratory_id, current_user, db)

    stmt = (
        select(ASTObservation)
        .options(
            selectinload(ASTObservation.organism),
            selectinload(ASTObservation.antibiotic),
        )
        .where(ASTObservation.laboratory_id == laboratory_id)
    )

    if organism_id:
        stmt = stmt.where(ASTObservation.organism_id == organism_id)
    if antibiotic_id:
        stmt = stmt.where(ASTObservation.antibiotic_id == antibiotic_id)
    if raw_phenotype:
        stmt = stmt.where(ASTObservation.raw_phenotype == raw_phenotype.upper())

    stmt = stmt.order_by(ASTObservation.collection_date.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/observations/{observation_id}",
    response_model=ASTObservationResponse,
    summary="Get Single AST Observation",
)
async def get_ast_observation(
    observation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ASTObservation:
    """Retrieve full details and provenance for a single AST observation."""
    stmt = (
        select(ASTObservation)
        .options(
            selectinload(ASTObservation.organism),
            selectinload(ASTObservation.antibiotic),
        )
        .where(ASTObservation.id == observation_id)
    )
    result = await db.execute(stmt)
    obs = result.scalar_one_or_none()

    if not obs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AST observation not found.",
        )

    await verify_laboratory_access(obs.laboratory_id, current_user, db)
    return obs


@router.get(
    "/ingestion-jobs/{job_id}",
    response_model=ASTIngestionJobResponse,
    summary="Get Ingestion Job Status & Report",
)
async def get_ingestion_job(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ASTIngestionJob:
    """Retrieve the processing status and row-level validation feedback for an ingestion job."""
    stmt = select(ASTIngestionJob).where(ASTIngestionJob.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ingestion job not found.",
        )

    await verify_laboratory_access(job.laboratory_id, current_user, db)
    return job


@router.post(
    "/aggregates/compute",
    response_model=List[MonthlyASTAggregateResponse],
    summary="Compute Monthly Surveillance Aggregates",
)
async def compute_monthly_aggregates(
    payload: MonthlyAggregationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[MonthlyASTAggregate]:
    """
    Execute monthly surveillance aggregation for a laboratory and target bug-drug pairs.
    Enforces epidemiological denominator and date precision safeguards.
    """
    await verify_laboratory_access(payload.laboratory_id, current_user, db)

    aggregates = await MonthlyAggregationService.aggregate_observations(
        db=db,
        laboratory_id=payload.laboratory_id,
        organism_id=payload.organism_id,
        antibiotic_id=payload.antibiotic_id,
        start_year_month=payload.start_year_month,
        end_year_month=payload.end_year_month,
    )
    return aggregates


@router.get(
    "/aggregates",
    response_model=List[MonthlyASTAggregateResponse],
    summary="Query Monthly AST Aggregates",
)
async def list_monthly_aggregates(
    laboratory_id: uuid.UUID = Query(...),
    organism_id: Optional[uuid.UUID] = Query(default=None),
    antibiotic_id: Optional[uuid.UUID] = Query(default=None),
    year_month: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[MonthlyASTAggregate]:
    """Query pre-computed monthly surveillance aggregates."""
    await verify_laboratory_access(laboratory_id, current_user, db)

    stmt = select(MonthlyASTAggregate).where(MonthlyASTAggregate.laboratory_id == laboratory_id)
    if organism_id:
        stmt = stmt.where(MonthlyASTAggregate.organism_id == organism_id)
    if antibiotic_id:
        stmt = stmt.where(MonthlyASTAggregate.antibiotic_id == antibiotic_id)
    if year_month:
        stmt = stmt.where(MonthlyASTAggregate.year_month == year_month)

    stmt = stmt.order_by(MonthlyASTAggregate.year_month.asc())
    result = await db.execute(stmt)
    return result.scalars().all()
