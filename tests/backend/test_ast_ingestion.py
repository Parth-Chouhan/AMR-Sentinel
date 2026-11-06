"""
tests/backend/test_ast_ingestion.py
===================================
Tests for AST data ingestion service, CSV/JSON uploads, row-level validation feedback,
deduplication, and provenance preservation.
"""

from datetime import date
import io
import pytest
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTIngestionJob,
    ASTObservation,
    DatePrecision,
    IngestionJobStatus,
    RawPhenotype,
)
from app.models.laboratory import Laboratory
from app.models.reference import Antibiotic, Organism
from app.services.ast_ingestion_service import ASTIngestionService


@pytest.mark.asyncio
async def test_date_parsing_precisions():
    """Verify parsing for DAY, YEAR_MONTH, and YEAR date formats."""
    # DAY
    d1, p1, err1 = ASTIngestionService.parse_collection_date("2024-03-15")
    assert err1 is None
    assert d1 == date(2024, 3, 15)
    assert p1 == DatePrecision.DAY.value

    # YEAR_MONTH
    d2, p2, err2 = ASTIngestionService.parse_collection_date("2024-03")
    assert err2 is None
    assert d2 == date(2024, 3, 1)
    assert p2 == DatePrecision.YEAR_MONTH.value

    # YEAR
    d3, p3, err3 = ASTIngestionService.parse_collection_date("2024")
    assert err3 is None
    assert d3 == date(2024, 1, 1)
    assert p3 == DatePrecision.YEAR.value

    # Invalid date
    _, _, err4 = ASTIngestionService.parse_collection_date("invalid-date-string")
    assert err4 is not None


@pytest.mark.asyncio
async def test_phenotype_normalization_and_preservation():
    """Verify raw phenotype normalization and interpretable flags."""
    # Susceptible
    p1, interp1, res1, err1 = ASTIngestionService.normalize_phenotype("SUSCEPTIBLE")
    assert p1 == "SUSCEPTIBLE"
    assert interp1 is True
    assert res1 is False

    # Resistant abbreviation
    p2, interp2, res2, err2 = ASTIngestionService.normalize_phenotype("R")
    assert p2 == "RESISTANT"
    assert interp2 is True
    assert res2 is True

    # Intermediate
    p3, interp3, res3, err3 = ASTIngestionService.normalize_phenotype("I")
    assert p3 == "INTERMEDIATE"
    assert interp3 is True
    assert res3 is False

    # Not Defined
    p4, interp4, res4, err4 = ASTIngestionService.normalize_phenotype("NOT_DEFINED")
    assert p4 == "NOT_DEFINED"
    assert interp4 is False
    assert res4 is False

    # Invalid
    _, _, _, err5 = ASTIngestionService.normalize_phenotype("UNKNOWN_VALUE_XYZ")
    assert err5 is not None


@pytest.mark.asyncio
async def test_batch_ingestion_with_row_level_feedback(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
):
    """Verify batch processing captures row-level errors and persists valid rows."""
    rows = [
        # Row 1: Valid MIC observation
        {
            "isolate_id": "ISO-001",
            "organism": "Klebsiella pneumoniae",
            "antibiotic": "Meropenem",
            "collection_date": "2024-03-10",
            "mic_value_mg_l": 0.5,
            "raw_phenotype": "SUSCEPTIBLE",
            "source_record_id": "SRC-001",
        },
        # Row 2: Valid Disk diffusion observation
        {
            "isolate_id": "ISO-002",
            "organism": "Escherichia coli",
            "antibiotic": "Ciprofloxacin",
            "collection_date": "2024-03-12",
            "disk_zone_diameter_mm": 22.0,
            "raw_phenotype": "SUSCEPTIBLE",
            "source_record_id": "SRC-002",
        },
        # Row 3: Invalid - Negative MIC
        {
            "isolate_id": "ISO-003",
            "organism": "Escherichia coli",
            "antibiotic": "Gentamicin",
            "collection_date": "2024-03-14",
            "mic_value_mg_l": -2.0,
            "raw_phenotype": "RESISTANT",
        },
        # Row 4: Invalid - Zone diameter < 6mm
        {
            "isolate_id": "ISO-004",
            "organism": "Pseudomonas aeruginosa",
            "antibiotic": "Ceftazidime",
            "collection_date": "2024-03-15",
            "disk_zone_diameter_mm": 3.0,
            "raw_phenotype": "RESISTANT",
        },
        # Row 5: Invalid - Missing collection date
        {
            "isolate_id": "ISO-005",
            "organism": "Acinetobacter baumannii",
            "antibiotic": "Imipenem",
            "collection_date": "",
            "raw_phenotype": "RESISTANT",
        },
    ]

    job = await ASTIngestionService.process_batch(
        db=db_session,
        laboratory=test_laboratory,
        rows=rows,
        source_filename="test_batch.json",
        source_format="JSON",
    )

    assert job.total_rows == 5
    assert job.accepted_rows == 2
    assert job.rejected_rows == 3
    assert len(job.validation_errors) == 3

    # Check error details
    rejected_fields = [err["field"] for err in job.validation_errors]
    assert "mic_value_mg_l" in rejected_fields
    assert "disk_zone_diameter_mm" in rejected_fields
    assert "collection_date" in rejected_fields


@pytest.mark.asyncio
async def test_deduplication_handling(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
):
    """Verify duplicate source records or repeated isolate tests are flagged."""
    rows = [
        {
            "isolate_id": "ISO-REP-01",
            "organism": "Klebsiella pneumoniae",
            "antibiotic": "Meropenem",
            "collection_date": "2024-03-10",
            "mic_value_mg_l": 0.5,
            "raw_phenotype": "SUSCEPTIBLE",
            "source_record_id": "SRC-REP-01",
        },
        # Duplicate by source_record_id and isolate test key
        {
            "isolate_id": "ISO-REP-01",
            "organism": "Klebsiella pneumoniae",
            "antibiotic": "Meropenem",
            "collection_date": "2024-03-10",
            "mic_value_mg_l": 0.5,
            "raw_phenotype": "SUSCEPTIBLE",
            "source_record_id": "SRC-REP-01",
        },
    ]

    job = await ASTIngestionService.process_batch(
        db=db_session,
        laboratory=test_laboratory,
        rows=rows,
    )

    assert job.total_rows == 2
    assert job.accepted_rows == 2

    # Query observations from DB
    stmt = select(ASTObservation).where(ASTObservation.ingestion_job_id == job.id)
    res = await db_session.execute(stmt)
    observations = res.scalars().all()
    assert len(observations) == 2

    # Second record must be flagged as epidemiological duplicate
    duplicates = [o for o in observations if o.is_epidemiological_duplicate]
    assert len(duplicates) == 1


@pytest.mark.asyncio
async def test_csv_upload_api_endpoint(
    client: httpx.AsyncClient,
    test_laboratory: Laboratory,
    admin_headers: dict,
):
    """Test POST /api/v1/ast/observations/upload using multipart/form-data CSV."""
    csv_content = """isolate_id,organism,antibiotic,collection_date,mic_value_mg_l,raw_phenotype,source_record_id
ISO-CSV-01,Klebsiella pneumoniae,Meropenem,2024-04-01,1.0,SUSCEPTIBLE,CSV-001
ISO-CSV-02,Escherichia coli,Ciprofloxacin,2024-04-02,8.0,RESISTANT,CSV-002
"""
    files = {
        "file": ("test_ast.csv", csv_content.encode("utf-8"), "text/csv"),
    }
    data = {
        "laboratory_id": str(test_laboratory.id),
    }

    response = await client.post(
        "/api/v1/ast/observations/upload",
        files=files,
        data=data,
        headers=admin_headers,
    )
    assert response.status_code == 201

    job_data = response.json()
    assert job_data["total_rows"] == 2
    assert job_data["accepted_rows"] == 2
    assert job_data["rejected_rows"] == 0
    assert job_data["status"] == IngestionJobStatus.COMPLETED.value


@pytest.mark.asyncio
async def test_json_batch_api_endpoint(
    client: httpx.AsyncClient,
    test_laboratory: Laboratory,
    admin_headers: dict,
):
    """Test POST /api/v1/ast/observations/batch."""
    payload = {
        "laboratory_id": str(test_laboratory.id),
        "observations": [
            {
                "isolate_id": "ISO-JSON-01",
                "organism": "Pseudomonas aeruginosa",
                "antibiotic": "Ceftazidime",
                "collection_date": "2024-04-10",
                "mic_value_mg_l": 2.0,
                "raw_phenotype": "SUSCEPTIBLE",
            }
        ],
    }
    response = await client.post(
        "/api/v1/ast/observations/batch",
        json=payload,
        headers=admin_headers,
    )
    assert response.status_code == 201
    job_data = response.json()
    assert job_data["accepted_rows"] == 1


@pytest.mark.asyncio
async def test_query_ast_observations_and_detail(
    client: httpx.AsyncClient,
    test_laboratory: Laboratory,
    admin_headers: dict,
):
    """Test GET /api/v1/ast/observations and /observations/{id}."""
    # First ingest an observation
    payload = {
        "laboratory_id": str(test_laboratory.id),
        "observations": [
            {
                "isolate_id": "ISO-QUERY-01",
                "organism": "Klebsiella pneumoniae",
                "antibiotic": "Meropenem",
                "collection_date": "2024-04-15",
                "mic_value_mg_l": 0.25,
                "raw_phenotype": "SUSCEPTIBLE",
            }
        ],
    }
    await client.post(
        "/api/v1/ast/observations/batch",
        json=payload,
        headers=admin_headers,
    )

    # Query observations
    res = await client.get(
        f"/api/v1/ast/observations?laboratory_id={test_laboratory.id}",
        headers=admin_headers,
    )
    assert res.status_code == 200
    observations = res.json()
    assert len(observations) >= 1

    first_id = observations[0]["id"]
    detail_res = await client.get(
        f"/api/v1/ast/observations/{first_id}",
        headers=admin_headers,
    )
    assert detail_res.status_code == 200
    assert detail_res.json()["isolate_identifier"] == "ISO-QUERY-01"


@pytest.mark.asyncio
async def test_upload_cross_organization_forbidden(
    client: httpx.AsyncClient,
    external_laboratory: Laboratory,
    user_headers: dict,
):
    """Verify user cannot upload AST data to an external organization's laboratory."""
    payload = {
        "laboratory_id": str(external_laboratory.id),
        "observations": [
            {
                "organism": "E. coli",
                "antibiotic": "MEM",
                "collection_date": "2024-01-01",
                "raw_phenotype": "S",
            }
        ],
    }
    response = await client.post(
        "/api/v1/ast/observations/batch",
        json=payload,
        headers=user_headers,
    )
    assert response.status_code == 404
