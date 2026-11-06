"""
app/services/monthly_aggregation_service.py
===========================================
Monthly surveillance aggregation service for AST observations.
Aggregates isolate-level transactional records into monthly surveillance streams
for sequential change detection (CUSUM) and baseline integrity assessment.
"""

from collections import defaultdict
from datetime import date
from typing import Dict, List, Optional, Tuple
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTObservation,
    DatePrecision,
    MonthlyASTAggregate,
    RawPhenotype,
)


class MonthlyAggregationService:
    """
    Computes monthly surveillance aggregates according to strict epidemiological safeguards:
    - Excludes uninterpretable ('NOT_DEFINED') isolates from the resistance denominator.
    - Excludes observations with year-only date precision (never silently assigns them to a month).
    - Excludes marked epidemiological duplicate isolates to prevent repeat-testing bias.
    - Computes n_tested = n_susceptible + n_intermediate + n_resistant.
    - Calculates raw_resistance_proportion = n_resistant / n_tested.
    - Identifies sparse months (n_tested < 10) and missing months (n_tested == 0).
    """

    @classmethod
    async def aggregate_observations(
        cls,
        db: AsyncSession,
        laboratory_id: uuid.UUID,
        organism_id: Optional[uuid.UUID] = None,
        antibiotic_id: Optional[uuid.UUID] = None,
        start_year_month: Optional[str] = None,
        end_year_month: Optional[str] = None,
    ) -> List[MonthlyASTAggregate]:
        """
        Aggregate observations for a laboratory and target organism/antibiotic pairs.
        Persists or updates MonthlyASTAggregate records.
        """
        # Build query filters
        stmt = select(ASTObservation).where(ASTObservation.laboratory_id == laboratory_id)
        if organism_id:
            stmt = stmt.where(ASTObservation.organism_id == organism_id)
        if antibiotic_id:
            stmt = stmt.where(ASTObservation.antibiotic_id == antibiotic_id)

        result = await db.execute(stmt)
        observations = result.scalars().all()

        # Group observations by (organism_id, antibiotic_id, year_month)
        # Structure: key -> { 'tested': int, 'res': int, 'inter': int, 'susc': int, 'not_def': int, 'excluded': int }
        grouped: Dict[Tuple[uuid.UUID, uuid.UUID, str], Dict[str, int]] = defaultdict(
            lambda: {
                "tested": 0,
                "resistant": 0,
                "intermediate": 0,
                "susceptible": 0,
                "not_defined": 0,
                "excluded": 0,
            }
        )

        for obs in observations:
            # Rule 1: Date Precision Safeguard
            # Year-only collection dates lack calendar month provenance and MUST NOT be silently assigned.
            if obs.collection_date_precision == DatePrecision.YEAR.value:
                # Still record in exclusion count if mapped to an estimated year, or skip month grouping
                # To be conservative, we do not attach year-only records to any specific month index.
                continue

            year_month = obs.collection_date.strftime("%Y-%m")

            # Filter by date range if provided
            if start_year_month and year_month < start_year_month:
                continue
            if end_year_month and year_month > end_year_month:
                continue

            key = (obs.organism_id, obs.antibiotic_id, year_month)

            # Rule 2: Epidemiological Duplicate Safeguard
            if obs.is_epidemiological_duplicate:
                grouped[key]["excluded"] += 1
                continue

            # Rule 3: Phenotype Classification & Denominator Protection
            if obs.raw_phenotype == RawPhenotype.NOT_DEFINED.value:
                grouped[key]["not_defined"] += 1
                # NOT included in tested denominator
                continue

            if obs.raw_phenotype == RawPhenotype.RESISTANT.value:
                grouped[key]["resistant"] += 1
                grouped[key]["tested"] += 1
            elif obs.raw_phenotype == RawPhenotype.INTERMEDIATE.value:
                grouped[key]["intermediate"] += 1
                grouped[key]["tested"] += 1
            elif obs.raw_phenotype == RawPhenotype.SUSCEPTIBLE.value:
                grouped[key]["susceptible"] += 1
                grouped[key]["tested"] += 1
            else:
                grouped[key]["excluded"] += 1

        # Calculate month indices and upsert aggregates
        persisted_aggregates: List[MonthlyASTAggregate] = []

        # Find existing aggregates to update or replace
        for (org_id, abx_id, ym), counts in grouped.items():
            # Check if record already exists
            exist_stmt = select(MonthlyASTAggregate).where(
                MonthlyASTAggregate.laboratory_id == laboratory_id,
                MonthlyASTAggregate.organism_id == org_id,
                MonthlyASTAggregate.antibiotic_id == abx_id,
                MonthlyASTAggregate.year_month == ym,
            )
            exist_res = await db.execute(exist_stmt)
            agg = exist_res.scalar_one_or_none()

            n_tested = counts["tested"]
            n_res = counts["resistant"]
            n_inter = counts["intermediate"]
            n_susc = counts["susceptible"]
            n_not_def = counts["not_defined"]
            n_excl = counts["excluded"]

            # Compute proportion
            prop = (n_res / n_tested) if n_tested > 0 else 0.0
            is_sparse = n_tested < 10
            is_missing = n_tested == 0

            # Derive continuous month index: (year * 12 + month)
            y, m = map(int, ym.split("-"))
            month_index = y * 12 + m

            if agg:
                agg.n_tested = n_tested
                agg.n_resistant = n_res
                agg.n_intermediate = n_inter
                agg.n_susceptible = n_susc
                agg.n_not_defined = n_not_def
                agg.n_excluded = n_excl
                agg.raw_resistance_proportion = round(prop, 5)
                agg.is_sparse_month = is_sparse
                agg.is_missing_month = is_missing
                agg.month_index = month_index
            else:
                agg = MonthlyASTAggregate(
                    id=uuid.uuid4(),
                    laboratory_id=laboratory_id,
                    organism_id=org_id,
                    antibiotic_id=abx_id,
                    year_month=ym,
                    month_index=month_index,
                    n_tested=n_tested,
                    n_resistant=n_res,
                    n_intermediate=n_inter,
                    n_susceptible=n_susc,
                    n_not_defined=n_not_def,
                    n_excluded=n_excl,
                    raw_resistance_proportion=round(prop, 5),
                    is_sparse_month=is_sparse,
                    is_missing_month=is_missing,
                )
                db.add(agg)

            persisted_aggregates.append(agg)

        await db.commit()
        for agg in persisted_aggregates:
            await db.refresh(agg)

        # Sort by year_month ascending
        persisted_aggregates.sort(key=lambda a: a.year_month)
        return persisted_aggregates
