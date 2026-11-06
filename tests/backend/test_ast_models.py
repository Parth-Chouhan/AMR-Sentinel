"""
tests/backend/test_ast_models.py
================================
Unit tests for AST database models and microbiological integrity constraints.
Verifies strictly separate measurement columns, check constraints,
and uniqueness invariants.
"""

from datetime import date
import uuid
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ast import (
    ASTObservation,
    DatePrecision,
    MonthlyASTAggregate,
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


@pytest.mark.asyncio
async def test_reference_models_creation(db_session: AsyncSession):
    """Verify creation and uniqueness of reference entities."""
    org = Organism(
        organism_group="Pseudomonas aeruginosa",
        scientific_name="Pseudomonas aeruginosa PAO1",
        genus="Pseudomonas",
        species="aeruginosa",
        tax_id=287,
    )
    abx = Antibiotic(
        name="Ciprofloxacin",
        code="CIP",
        drug_class="Fluoroquinolones",
    )
    method = TestingMethod(
        method_type=MethodType.BROTH_MICRODILUTION.value,
        platform_name="Sensititre Custom Plate",
        manufacturer="Thermo Fisher",
    )
    std = TestingStandard(
        standard_organization=StandardOrganization.EUCAST.value,
        edition_version="v14.0 (2024)",
        publication_year=2024,
    )

    db_session.add_all([org, abx, method, std])
    await db_session.commit()

    assert org.id is not None
    assert abx.id is not None
    assert method.id is not None
    assert std.id is not None

    # Duplicate standard organization + version must fail
    std_dup = TestingStandard(
        standard_organization=StandardOrganization.EUCAST.value,
        edition_version="v14.0 (2024)",
        publication_year=2024,
    )
    db_session.add(std_dup)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_ast_observation_mic_and_disk_separation(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify MIC and disk diffusion are distinct typed columns and raw phenotype is preserved."""
    obs = ASTObservation(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        isolate_identifier="ISO_1234",
        collection_date=date(2024, 3, 15),
        collection_date_precision=DatePrecision.DAY.value,
        mic_value_mg_l=0.5,
        disk_zone_diameter_mm=None,  # Not measured via disk diffusion
        raw_phenotype=RawPhenotype.SUSCEPTIBLE.value,
        is_interpretable=True,
        is_resistant=False,
        source_dataset="MANUAL_ENTRY",
    )
    db_session.add(obs)
    await db_session.commit()

    assert obs.mic_value_mg_l == 0.5
    assert obs.disk_zone_diameter_mm is None
    assert obs.raw_phenotype == "SUSCEPTIBLE"
    assert obs.is_resistant is False


@pytest.mark.asyncio
async def test_ast_observation_mic_positive_constraint(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify check constraint rejects non-positive MIC values (<= 0)."""
    obs = ASTObservation(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        collection_date=date(2024, 3, 15),
        collection_date_precision=DatePrecision.DAY.value,
        mic_value_mg_l=-1.0,  # Impossible MIC value
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    db_session.add(obs)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_ast_observation_disk_zone_min_6mm_constraint(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify check constraint rejects disk diffusion zone diameter < 6.0 mm (disk size)."""
    obs = ASTObservation(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        collection_date=date(2024, 3, 15),
        collection_date_precision=DatePrecision.DAY.value,
        disk_zone_diameter_mm=4.0,  # Impossible zone diameter smaller than the 6mm disk
        raw_phenotype=RawPhenotype.RESISTANT.value,
        is_interpretable=True,
        is_resistant=True,
    )
    db_session.add(obs)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_monthly_ast_aggregate_uniqueness(
    db_session: AsyncSession,
    test_laboratory: Laboratory,
    test_organism: Organism,
    test_antibiotic: Antibiotic,
):
    """Verify unique constraint on (laboratory_id, organism_id, antibiotic_id, year_month)."""
    agg1 = MonthlyASTAggregate(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        year_month="2024-01",
        month_index=1,
        n_tested=50,
        n_resistant=10,
        n_intermediate=5,
        n_susceptible=35,
        n_not_defined=0,
        n_excluded=0,
        raw_resistance_proportion=0.20,
        is_sparse_month=False,
        is_missing_month=False,
    )
    db_session.add(agg1)
    await db_session.commit()

    agg_dup = MonthlyASTAggregate(
        laboratory_id=test_laboratory.id,
        organism_id=test_organism.id,
        antibiotic_id=test_antibiotic.id,
        year_month="2024-01",
        month_index=1,
        n_tested=60,
        n_resistant=12,
        n_intermediate=6,
        n_susceptible=42,
        n_not_defined=0,
        n_excluded=0,
        raw_resistance_proportion=0.20,
        is_sparse_month=False,
        is_missing_month=False,
    )
    db_session.add(agg_dup)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()
