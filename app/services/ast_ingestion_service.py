"""
app/services/ast_ingestion_service.py
=====================================
Service for validating, resolving references, deduplicating, and persisting
antimicrobial susceptibility testing (AST) observations from CSV and JSON batches.
"""

import csv
from datetime import date, datetime, timezone
import io
import re
from typing import Any, Dict, List, Optional, Set, Tuple
import uuid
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
from app.models.reference import (
    Antibiotic,
    MethodType,
    Organism,
    StandardOrganization,
    TestingMethod,
    TestingStandard,
)
from app.schemas.ast import RowValidationFeedback


class ASTIngestionService:
    """Orchestrates validation, reference resolution, and persistence for AST records."""

    @staticmethod
    def parse_collection_date(
        date_str: str,
        explicit_precision: Optional[str] = None,
    ) -> Tuple[Optional[date], Optional[str], Optional[str]]:
        """
        Parse date string supporting YYYY-MM-DD, YYYY-MM, or YYYY.
        Returns: (parsed_date, precision, error_message)
        """
        if not date_str or not str(date_str).strip():
            return None, None, "Collection date is required."

        clean = str(date_str).strip()

        # Match YYYY-MM-DD (Day precision)
        if re.match(r"^\d{4}-\d{2}-\d{2}$", clean):
            try:
                parsed = datetime.strptime(clean, "%Y-%m-%d").date()
                precision = explicit_precision or DatePrecision.DAY.value
                return parsed, precision, None
            except ValueError:
                return None, None, f"Invalid calendar date: '{clean}'"

        # Match YYYY-MM (Month precision)
        if re.match(r"^\d{4}-\d{2}$", clean):
            try:
                parsed = datetime.strptime(f"{clean}-01", "%Y-%m-%d").date()
                precision = explicit_precision or DatePrecision.YEAR_MONTH.value
                return parsed, precision, None
            except ValueError:
                return None, None, f"Invalid year-month date: '{clean}'"

        # Match YYYY (Year precision)
        if re.match(r"^\d{4}$", clean):
            try:
                year_int = int(clean)
                if year_int < 1900 or year_int > 2100:
                    return None, None, f"Year out of reasonable range: {year_int}"
                parsed = date(year_int, 1, 1)
                precision = explicit_precision or DatePrecision.YEAR.value
                return parsed, precision, None
            except ValueError:
                return None, None, f"Invalid year date: '{clean}'"

        return None, None, f"Unrecognized date format '{clean}'. Must be YYYY-MM-DD, YYYY-MM, or YYYY."

    @staticmethod
    def normalize_phenotype(pheno_str: Any) -> Tuple[Optional[str], Optional[bool], Optional[bool], Optional[str]]:
        """
        Validate and normalize raw phenotype string.
        Returns: (raw_phenotype, is_interpretable, is_resistant, error_message)
        """
        if not pheno_str or not str(pheno_str).strip():
            return None, None, None, "Raw phenotype is required."

        norm = str(pheno_str).strip().upper()

        # Handle standard representations & abbreviations
        mapping = {
            "S": RawPhenotype.SUSCEPTIBLE.value,
            "SUSCEPTIBLE": RawPhenotype.SUSCEPTIBLE.value,
            "I": RawPhenotype.INTERMEDIATE.value,
            "INTERMEDIATE": RawPhenotype.INTERMEDIATE.value,
            "R": RawPhenotype.RESISTANT.value,
            "RESISTANT": RawPhenotype.RESISTANT.value,
            "NOT_DEFINED": RawPhenotype.NOT_DEFINED.value,
            "UNKNOWN": RawPhenotype.NOT_DEFINED.value,
            "ND": RawPhenotype.NOT_DEFINED.value,
            "NA": RawPhenotype.NOT_DEFINED.value,
        }

        if norm not in mapping:
            return None, None, None, f"Invalid raw phenotype '{pheno_str}'. Must be SUSCEPTIBLE, INTERMEDIATE, RESISTANT, or NOT_DEFINED."

        final_pheno = mapping[norm]
        is_interpretable = final_pheno in {
            RawPhenotype.SUSCEPTIBLE.value,
            RawPhenotype.INTERMEDIATE.value,
            RawPhenotype.RESISTANT.value,
        }
        is_resistant = final_pheno == RawPhenotype.RESISTANT.value

        return final_pheno, is_interpretable, is_resistant, None

    @classmethod
    async def resolve_or_create_organism(
        cls,
        db: AsyncSession,
        organism_name: str,
        cache: Dict[str, Organism],
    ) -> Organism:
        """Resolve organism by scientific name, case-insensitively, with local caching."""
        clean_name = organism_name.strip()
        key = clean_name.lower()
        if key in cache:
            return cache[key]

        # Query database
        stmt = select(Organism).where(Organism.scientific_name.ilike(clean_name))
        result = await db.execute(stmt)
        org = result.scalar_one_or_none()

        if not org:
            # Auto-provision reference organism
            parts = clean_name.split()
            genus = parts[0] if parts else "Unknown"
            species = parts[1] if len(parts) > 1 else "sp."
            org = Organism(
                scientific_name=clean_name,
                organism_group=clean_name,
                genus=genus,
                species=species,
            )
            db.add(org)
            await db.flush()

        cache[key] = org
        return org

    @classmethod
    async def resolve_or_create_antibiotic(
        cls,
        db: AsyncSession,
        antibiotic_identifier: str,
        cache: Dict[str, Antibiotic],
    ) -> Antibiotic:
        """Resolve antibiotic by code or name, case-insensitively, with local caching."""
        clean = antibiotic_identifier.strip()
        key = clean.lower()
        if key in cache:
            return cache[key]

        # Query by code first, then name
        stmt = select(Antibiotic).where(
            (Antibiotic.code.ilike(clean)) | (Antibiotic.name.ilike(clean))
        )
        result = await db.execute(stmt)
        abx = result.scalar_one_or_none()

        if not abx:
            code = clean.upper()[:20]
            abx = Antibiotic(
                name=clean,
                code=code,
                drug_class="Unclassified",
            )
            db.add(abx)
            await db.flush()

        cache[key] = abx
        return abx

    @classmethod
    async def resolve_testing_method(
        cls,
        db: AsyncSession,
        method_str: Optional[str],
        cache: Dict[str, TestingMethod],
    ) -> Optional[TestingMethod]:
        """Resolve optional testing method platform."""
        if not method_str or not str(method_str).strip():
            return None
        clean = str(method_str).strip()
        key = clean.lower()
        if key in cache:
            return cache[key]

        stmt = select(TestingMethod).where(
            (TestingMethod.platform_name.ilike(clean)) | (TestingMethod.method_type.ilike(clean))
        )
        result = await db.execute(stmt)
        method = result.scalar_one_or_none()

        if not method:
            method = TestingMethod(
                method_type=MethodType.OTHER.value,
                platform_name=clean,
            )
            db.add(method)
            await db.flush()

        cache[key] = method
        return method

    @classmethod
    async def resolve_testing_standard(
        cls,
        db: AsyncSession,
        standard_str: Optional[str],
        version_str: Optional[str],
        cache: Dict[str, TestingStandard],
    ) -> Optional[TestingStandard]:
        """Resolve optional clinical standard (CLSI, EUCAST)."""
        if not standard_str or not str(standard_str).strip():
            return None
        clean_org = str(standard_str).strip().upper()
        clean_ver = str(version_str).strip() if version_str else "Standard Edition"
        key = f"{clean_org}_{clean_ver}".lower()
        if key in cache:
            return cache[key]

        stmt = select(TestingStandard).where(
            TestingStandard.standard_organization.ilike(clean_org),
            TestingStandard.edition_version.ilike(clean_ver),
        )
        result = await db.execute(stmt)
        std = result.scalar_one_or_none()

        if not std:
            std = TestingStandard(
                standard_organization=clean_org if clean_org in StandardOrganization.__members__ else StandardOrganization.OTHER.value,
                edition_version=clean_ver,
                publication_year=datetime.now(timezone.utc).year,
            )
            db.add(std)
            await db.flush()

        cache[key] = std
        return std

    @classmethod
    def parse_csv_content(cls, content: str) -> List[Dict[str, Any]]:
        """Parse raw CSV text into a list of row dictionaries."""
        if not content or not content.strip():
            raise ValueError("CSV file content is empty.")

        reader = csv.DictReader(io.StringIO(content))
        if not reader.fieldnames:
            raise ValueError("CSV missing required column headers.")

        field_set = {f.strip().lower() for f in reader.fieldnames if f}
        has_org = any(f in field_set for f in ("organism", "organism_name", "scientific_name"))
        has_abx = any(f in field_set for f in ("antibiotic", "antibiotic_code", "antibiotic_name"))
        if not has_org or not has_abx:
            raise ValueError("CSV missing required column headers: must include organism and antibiotic columns.")

        rows = []
        for row in reader:
            # Strip whitespace from keys and values
            cleaned_row = {
                (k.strip() if k else ""): (v.strip() if v else None)
                for k, v in row.items()
                if k
            }
            rows.append(cleaned_row)
        return rows

    @classmethod
    async def process_batch(
        cls,
        db: AsyncSession,
        laboratory: Laboratory,
        rows: List[Dict[str, Any]],
        source_filename: str = "batch_upload",
        source_format: str = "CSV",
        user_id: Optional[uuid.UUID] = None,
        idempotency_key: Optional[str] = None,
    ) -> ASTIngestionJob:
        """
        Validate, resolve references, deduplicate, and persist AST records.
        Records row-level feedback for all accepted and rejected rows.
        Supports batch idempotency and cross-batch epidemiological deduplication.
        """
        job = ASTIngestionJob(
            id=uuid.uuid4(),
            laboratory_id=laboratory.id,
            created_by_user_id=user_id,
            status=IngestionJobStatus.PROCESSING.value,
            source_filename=source_filename,
            source_format=source_format,
            idempotency_key=idempotency_key,
            total_rows=len(rows),
            accepted_rows=0,
            rejected_rows=0,
            started_at=datetime.now(timezone.utc),
        )
        db.add(job)
        await db.flush()

        validation_errors: List[Dict[str, Any]] = []
        accepted_observations: List[ASTObservation] = []

        # Local lookup caches to minimize DB queries during batch
        org_cache: Dict[str, Organism] = {}
        abx_cache: Dict[str, Antibiotic] = {}
        method_cache: Dict[str, TestingMethod] = {}
        std_cache: Dict[str, TestingStandard] = {}

        # In-memory batch duplicate tracking
        batch_source_record_ids: Set[str] = set()
        batch_isolate_test_keys: Set[Tuple[str, uuid.UUID, uuid.UUID, date]] = set()

        # Cross-batch database duplicate tracking for this laboratory
        incoming_src_ids = [
            str(r.get("source_record_id")).strip()
            for r in rows
            if r.get("source_record_id") and str(r.get("source_record_id")).strip()
        ]
        existing_db_source_ids: Set[str] = set()
        if incoming_src_ids:
            src_stmt = select(ASTObservation.source_record_id).where(
                ASTObservation.laboratory_id == laboratory.id,
                ASTObservation.source_record_id.in_(incoming_src_ids),
            )
            src_res = await db.execute(src_stmt)
            existing_db_source_ids = set(src_res.scalars().all())

        incoming_iso_ids = [
            str(r.get("isolate_id") or r.get("isolate_identifier")).strip()
            for r in rows
            if (r.get("isolate_id") or r.get("isolate_identifier"))
        ]
        existing_db_test_keys: Set[Tuple[str, uuid.UUID, uuid.UUID, date]] = set()
        if incoming_iso_ids:
            iso_stmt = select(
                ASTObservation.isolate_identifier,
                ASTObservation.organism_id,
                ASTObservation.antibiotic_id,
                ASTObservation.collection_date,
            ).where(
                ASTObservation.laboratory_id == laboratory.id,
                ASTObservation.isolate_identifier.in_(incoming_iso_ids),
            )
            iso_res = await db.execute(iso_stmt)
            existing_db_test_keys = {(r[0], r[1], r[2], r[3]) for r in iso_res.all()}

        for idx, row in enumerate(rows, start=1):
            isolate_id = row.get("isolate_id") or row.get("isolate_identifier")
            source_record_id = row.get("source_record_id")

            # 1. Required field checks
            organism_name = row.get("organism") or row.get("organism_name") or row.get("scientific_name")
            if not organism_name:
                validation_errors.append(
                    RowValidationFeedback(
                        row_index=idx,
                        status="REJECTED",
                        isolate_id=isolate_id,
                        source_record_id=source_record_id,
                        field="organism",
                        rejection_reason="Organism name is missing.",
                    ).model_dump()
                )
                continue

            antibiotic_name = row.get("antibiotic") or row.get("antibiotic_code") or row.get("antibiotic_name")
            if not antibiotic_name:
                validation_errors.append(
                    RowValidationFeedback(
                        row_index=idx,
                        status="REJECTED",
                        isolate_id=isolate_id,
                        source_record_id=source_record_id,
                        field="antibiotic",
                        rejection_reason="Antibiotic identifier is missing.",
                    ).model_dump()
                )
                continue

            # 2. Date and precision parsing
            raw_date = row.get("collection_date")
            raw_prec = row.get("collection_date_precision")
            coll_date, precision, date_err = cls.parse_collection_date(raw_date, raw_prec)
            if date_err:
                validation_errors.append(
                    RowValidationFeedback(
                        row_index=idx,
                        status="REJECTED",
                        isolate_id=isolate_id,
                        source_record_id=source_record_id,
                        field="collection_date",
                        rejection_reason=date_err,
                    ).model_dump()
                )
                continue

            # Optional test_date
            test_date = None
            if row.get("test_date") or row.get("ast_test_date"):
                t_date_str = row.get("test_date") or row.get("ast_test_date")
                parsed_t_date, _, _ = cls.parse_collection_date(t_date_str)
                test_date = parsed_t_date

            # 3. Phenotype validation
            raw_pheno = row.get("raw_phenotype") or row.get("phenotype")
            pheno, is_interp, is_res, pheno_err = cls.normalize_phenotype(raw_pheno)
            if pheno_err:
                validation_errors.append(
                    RowValidationFeedback(
                        row_index=idx,
                        status="REJECTED",
                        isolate_id=isolate_id,
                        source_record_id=source_record_id,
                        field="raw_phenotype",
                        rejection_reason=pheno_err,
                    ).model_dump()
                )
                continue

            # 4. Strictly separate quantitative measurement validation
            mic_val = None
            if row.get("mic_value_mg_l") is not None and str(row.get("mic_value_mg_l")).strip() != "":
                try:
                    mic_float = float(row.get("mic_value_mg_l"))
                    if mic_float <= 0:
                        validation_errors.append(
                            RowValidationFeedback(
                                row_index=idx,
                                status="REJECTED",
                                isolate_id=isolate_id,
                                source_record_id=source_record_id,
                                field="mic_value_mg_l",
                                rejection_reason=f"MIC value must be positive (> 0 mg/L), got {mic_float}.",
                            ).model_dump()
                        )
                        continue
                    mic_val = mic_float
                except (ValueError, TypeError):
                    validation_errors.append(
                        RowValidationFeedback(
                            row_index=idx,
                            status="REJECTED",
                            isolate_id=isolate_id,
                            source_record_id=source_record_id,
                            field="mic_value_mg_l",
                            rejection_reason=f"Invalid numeric value for MIC: '{row.get('mic_value_mg_l')}'.",
                        ).model_dump()
                    )
                    continue

            disk_val = None
            if row.get("disk_zone_diameter_mm") is not None and str(row.get("disk_zone_diameter_mm")).strip() != "":
                try:
                    disk_float = float(row.get("disk_zone_diameter_mm"))
                    if disk_float < 6.0:
                        validation_errors.append(
                            RowValidationFeedback(
                                row_index=idx,
                                status="REJECTED",
                                isolate_id=isolate_id,
                                source_record_id=source_record_id,
                                field="disk_zone_diameter_mm",
                                rejection_reason=f"Disk zone diameter cannot be less than 6.0 mm (size of the paper disk), got {disk_float}.",
                            ).model_dump()
                        )
                        continue
                    disk_val = disk_float
                except (ValueError, TypeError):
                    validation_errors.append(
                        RowValidationFeedback(
                            row_index=idx,
                            status="REJECTED",
                            isolate_id=isolate_id,
                            source_record_id=source_record_id,
                            field="disk_zone_diameter_mm",
                            rejection_reason=f"Invalid numeric value for disk zone diameter: '{row.get('disk_zone_diameter_mm')}'.",
                        ).model_dump()
                    )
                    continue

            # 5. Resolve reference entities
            org = await cls.resolve_or_create_organism(db, organism_name, org_cache)
            abx = await cls.resolve_or_create_antibiotic(db, antibiotic_name, abx_cache)
            method = await cls.resolve_testing_method(db, row.get("testing_method"), method_cache)
            standard = await cls.resolve_testing_standard(
                db,
                row.get("testing_standard"),
                row.get("standard_version"),
                std_cache,
            )

            # 6. Deduplication checks (both within current batch and across prior DB observations)
            is_dup = False
            # Deduplication key 1: source_record_id
            if source_record_id:
                if source_record_id in batch_source_record_ids or source_record_id in existing_db_source_ids:
                    is_dup = True
                else:
                    batch_source_record_ids.add(source_record_id)

            # Deduplication key 2: (isolate_id, org.id, abx.id, coll_date)
            if isolate_id and coll_date:
                key2 = (isolate_id, org.id, abx.id, coll_date)
                if key2 in batch_isolate_test_keys or key2 in existing_db_test_keys:
                    is_dup = True
                else:
                    batch_isolate_test_keys.add(key2)

            # Create observation
            obs = ASTObservation(
                id=uuid.uuid4(),
                laboratory_id=laboratory.id,
                organism_id=org.id,
                antibiotic_id=abx.id,
                testing_method_id=method.id if method else None,
                testing_standard_id=standard.id if standard else None,
                ingestion_job_id=job.id,
                isolate_identifier=isolate_id,
                specimen_type=row.get("specimen_type"),
                collection_date=coll_date,
                collection_date_precision=precision,
                ast_test_date=test_date,
                measurement_sign=row.get("measurement_sign"),
                mic_value_mg_l=mic_val,
                disk_zone_diameter_mm=disk_val,
                raw_phenotype=pheno,
                is_interpretable=is_interp,
                is_resistant=is_res,
                is_epidemiological_duplicate=is_dup,
                vendor=row.get("vendor"),
                standard_version=row.get("standard_version"),
                source_dataset=row.get("source_dataset") or "BATCH_UPLOAD",
                source_record_id=source_record_id,
            )
            db.add(obs)
            accepted_observations.append(obs)

        # Update and finalize job
        job.accepted_rows = len(accepted_observations)
        job.rejected_rows = len(validation_errors)
        job.validation_errors = validation_errors
        job.status = IngestionJobStatus.COMPLETED.value
        job.completed_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(job)
        return job
