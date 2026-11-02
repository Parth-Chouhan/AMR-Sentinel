"""
tests/test_external_ast_analysis.py
===================================
Unit and integration test suite for Milestone 7.3:
Descriptive External AST Dataset Analysis.

Tests:
1. Schema validation on enriched AST dataset.
2. Schema validation failure on missing required columns.
3. Phenotypic resistance calculation strictly excludes 'not defined' from denominator.
4. Intermediate isolates are counted in interpretable denominator and non-susceptible numerator.
5. Zero interpretable records produce NaN proportions rather than ZeroDivisionError.
6. Wilson score confidence interval hand-check.
7. Testing standard separation (CLSI vs. EUCAST).
8. Separation of MIC (mg/L) and Disk diffusion (mm) measurements.
9. Date precision filtering: annual vs. monthly eligibility (DAY & YEAR_MONTH eligible, YEAR annual-only).
10. Temporal analysis never substitutes Create date for Collection date.
11. Duplicate isolate detection and case study extraction (PDT000077415.3).
12. Geographic aggregation and Wilson interval bounds.
"""

from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import pytest

from src.external_ast_analysis import (
    REQUIRED_COLUMNS,
    analyze_geography,
    analyze_temporal_trends,
    calculate_resistance_metrics,
    investigate_platform_concordance,
    profile_quantitative_measurements,
    validate_ast_schema,
)


# ---------------------------------------------------------------------------
# Test 1: Schema Validation Passes on Valid DataFrame
# ---------------------------------------------------------------------------


def test_schema_validation_passes_on_valid_dataframe():
    """Verify validate_ast_schema succeeds when all required columns are present."""
    data = {col: ["sample_val"] for col in REQUIRED_COLUMNS}
    df = pd.DataFrame(data)
    is_valid, errors = validate_ast_schema(df)
    assert is_valid, f"Expected valid schema, got errors: {errors}"
    assert len(errors) == 0


# ---------------------------------------------------------------------------
# Test 2: Schema Validation Detects Missing Required Column
# ---------------------------------------------------------------------------


def test_schema_validation_detects_missing_column():
    """Verify validate_ast_schema fails when a required column is omitted."""
    data = {col: ["sample_val"] for col in REQUIRED_COLUMNS if col != "Testing standard"}
    df = pd.DataFrame(data)
    is_valid, errors = validate_ast_schema(df)
    assert not is_valid
    assert any("Testing standard" in e for e in errors)


# ---------------------------------------------------------------------------
# Test 3: Phenotypic Resistance Strictly Excludes 'Not Defined' from Denominator
# ---------------------------------------------------------------------------


def test_phenotypic_resistance_strictly_excludes_not_defined():
    """
    Verify hand-checkable example:
    10 Susceptible, 2 Resistant, 5 Not Defined.
    Interpretable denominator must be 12 (NOT 17).
    Resistance proportion must be 2 / 12 = 0.1667 (16.67%).
    """
    df = pd.DataFrame(
        {
            "Resistance phenotype": ["susceptible"] * 10
            + ["resistant"] * 2
            + ["not defined"] * 5
        }
    )
    res = calculate_resistance_metrics(df)
    assert res["total_records"].iloc[0] == 17
    assert res["susceptible_count"].iloc[0] == 10
    assert res["resistant_count"].iloc[0] == 2
    assert res["not_defined_count"].iloc[0] == 5
    assert res["interpretable_count"].iloc[0] == 12
    assert res["resistance_percent"].iloc[0] == 16.67
    assert res["resistance_proportion"].iloc[0] == round(2 / 12, 4)


# ---------------------------------------------------------------------------
# Test 4: Intermediate Isolates Counted in Interpretable and Non-Susceptible
# ---------------------------------------------------------------------------


def test_intermediate_isolates_counted_in_interpretable_and_non_susceptible():
    """
    Verify hand-checkable example:
    8 Susceptible, 1 Intermediate, 1 Resistant.
    Interpretable = 10.
    Resistance proportion = 1 / 10 = 10.0%.
    Non-susceptible proportion (Resistant + Intermediate) = 2 / 10 = 20.0%.
    """
    df = pd.DataFrame(
        {
            "Resistance phenotype": ["susceptible"] * 8
            + ["intermediate"] * 1
            + ["resistant"] * 1
        }
    )
    res = calculate_resistance_metrics(df)
    assert res["interpretable_count"].iloc[0] == 10
    assert res["intermediate_count"].iloc[0] == 1
    assert res["resistant_count"].iloc[0] == 1
    assert res["resistance_percent"].iloc[0] == 10.0
    assert res["non_susceptible_count"].iloc[0] == 2
    assert res["non_susceptible_percent"].iloc[0] == 20.0


# ---------------------------------------------------------------------------
# Test 5: Zero Interpretable Records Produces NaN Without Exception
# ---------------------------------------------------------------------------


def test_zero_interpretable_records_produces_nan():
    """Verify that a group with only 'not defined' records safely yields NaN proportions."""
    df = pd.DataFrame({"Resistance phenotype": ["not defined", "undefined", "none"]})
    res = calculate_resistance_metrics(df)
    assert res["total_records"].iloc[0] == 3
    assert res["interpretable_count"].iloc[0] == 0
    assert np.isnan(res["resistance_proportion"].iloc[0])
    assert np.isnan(res["resistance_ci_lower_percent"].iloc[0])


# ---------------------------------------------------------------------------
# Test 6: Wilson Score Confidence Interval Hand-Check
# ---------------------------------------------------------------------------


def test_wilson_confidence_interval_hand_check():
    """
    Verify Wilson score interval against known hand-calculated bounds:
    10 resistant out of 100 interpretable (p_hat = 0.10, 95% CI).
    Expected: lower ~ 0.0552 (5.52%), upper ~ 0.1744 (17.44%).
    """
    df = pd.DataFrame(
        {"Resistance phenotype": ["resistant"] * 10 + ["susceptible"] * 90}
    )
    res = calculate_resistance_metrics(df)
    ci_l = res["resistance_ci_lower_percent"].iloc[0]
    ci_u = res["resistance_ci_upper_percent"].iloc[0]
    assert pytest.approx(ci_l, abs=0.05) == 5.52
    assert pytest.approx(ci_u, abs=0.05) == 17.44
    assert ci_l < 10.0 < ci_u


# ---------------------------------------------------------------------------
# Test 7: Testing Standard Separation (CLSI vs. EUCAST)
# ---------------------------------------------------------------------------


def test_testing_standard_separation():
    """Verify calculate_resistance_metrics keeps CLSI and EUCAST stratified without combining."""
    df = pd.DataFrame(
        {
            "Testing standard": ["CLSI", "CLSI", "EUCAST", "EUCAST"],
            "Resistance phenotype": ["susceptible", "resistant", "susceptible", "susceptible"],
        }
    )
    res = calculate_resistance_metrics(df, group_col="Testing standard")
    assert len(res) == 2
    clsi_row = res[res["Testing standard"] == "CLSI"].iloc[0]
    eucast_row = res[res["Testing standard"] == "EUCAST"].iloc[0]
    assert clsi_row["resistance_percent"] == 50.0
    assert eucast_row["resistance_percent"] == 0.0


# ---------------------------------------------------------------------------
# Test 8: Separation of MIC and Disk Diffusion Measurements
# ---------------------------------------------------------------------------


def test_mic_and_disk_diffusion_separation():
    """Verify profile_quantitative_measurements profiles MIC and disk diffusion separately."""
    df = pd.DataFrame(
        {
            "MIC (mg/L)": [0.06, 0.25, 1.0, 4.0, np.nan],
            "Disk diffusion (mm)": [np.nan, np.nan, np.nan, np.nan, 28.0],
        }
    )
    quant = profile_quantitative_measurements(df)
    assert quant["mic_summary"]["available_records"] == 4
    assert quant["mic_summary"]["missing_records"] == 1
    assert quant["disk_summary"]["available_records"] == 1
    assert quant["disk_summary"]["missing_records"] == 4
    assert quant["disk_summary"]["mean_diameter_mm"] == 28.0


# ---------------------------------------------------------------------------
# Test 9: Date Precision Filtering for Annual vs. Monthly Eligibility
# ---------------------------------------------------------------------------


def test_date_precision_filtering_annual_vs_monthly():
    """
    Verify temporal eligibility:
    - DAY (2020-05-12) -> eligible for annual AND monthly.
    - YEAR_MONTH (2020-06) -> eligible for annual AND monthly.
    - YEAR (2020) -> eligible for annual ONLY, excluded from monthly.
    """
    df = pd.DataFrame(
        {
            "normalized_collection_date": ["2020-05-12", "2020-06", "2020"],
            "collection_date_precision": ["DAY", "YEAR_MONTH", "YEAR"],
            "Resistance phenotype": ["susceptible", "susceptible", "resistant"],
        }
    )
    annual_df, monthly_df = analyze_temporal_trends(df)

    # Annual should include all 3 records
    assert len(annual_df) == 1
    assert annual_df["year"].iloc[0] == "2020"
    assert annual_df["total_records"].iloc[0] == 3

    # Monthly should include ONLY the 2 records with DAY or YEAR_MONTH
    assert len(monthly_df) == 2
    assert "2020-05" in monthly_df["year_month"].values
    assert "2020-06" in monthly_df["year_month"].values
    assert monthly_df["total_records"].sum() == 2


# ---------------------------------------------------------------------------
# Test 10: Temporal Analysis Never Substitutes Create Date for Collection Date
# ---------------------------------------------------------------------------


def test_never_substitute_create_date_for_collection_date():
    """Verify temporal analysis operates strictly on normalized_collection_date."""
    df = pd.DataFrame(
        {
            "normalized_collection_date": ["2015-03-01"],
            "Create date": ["2024-10-15"],  # NCBI deposition date
            "collection_date_precision": ["DAY"],
            "Resistance phenotype": ["susceptible"],
        }
    )
    annual_df, monthly_df = analyze_temporal_trends(df)
    assert annual_df["year"].iloc[0] == "2015", "Must use collection date year 2015, NOT create date 2024"
    assert monthly_df["year_month"].iloc[0] == "2015-03"


# ---------------------------------------------------------------------------
# Test 11: Duplicate Isolate Case Study Detection (PDT000077415.3)
# ---------------------------------------------------------------------------


def test_duplicate_isolate_case_study_detection():
    """Verify investigate_platform_concordance identifies and extracts dual-tested isolate."""
    df = pd.DataFrame(
        [
            {
                "Isolate": "PDT000077415.3",
                "Laboratory typing platform": "KB panel",
                "Vendor": "Becton Dickinson",
                "Laboratory typing method version or reagent": "Disk difussion method",
                "Testing standard": "CLSI",
                "Disk diffusion (mm)": 15.0,
                "MIC (mg/L)": np.nan,
                "Resistance phenotype": "resistant",
            },
            {
                "Isolate": "PDT000077415.3",
                "Laboratory typing platform": "Vitek",
                "Vendor": "Biomérieux",
                "Laboratory typing method version or reagent": "Vitek 2 GN",
                "Testing standard": "CLSI",
                "Disk diffusion (mm)": np.nan,
                "MIC (mg/L)": 2.0,
                "Resistance phenotype": "intermediate",
            },
            {
                "Isolate": "PDT000010000.1",
                "Laboratory typing platform": "Sensititre",
                "Vendor": "Thermo Fisher",
                "Laboratory typing method version or reagent": "96-Well Plate",
                "Testing standard": "CLSI",
                "Disk diffusion (mm)": np.nan,
                "MIC (mg/L)": 0.06,
                "Resistance phenotype": "susceptible",
            },
        ]
    )
    plat_res = investigate_platform_concordance(df)
    assert plat_res["total_duplicate_isolate_records"] == 2
    assert plat_res["unique_duplicate_isolates_count"] == 1
    assert "PDT000077415.3" in plat_res["duplicate_isolate_ids"]
    cs = plat_res["dual_testing_case_study"]
    assert cs is not None
    assert cs["isolate"] == "PDT000077415.3"
    assert cs["test_1"]["disk_diffusion_mm"] == 15.0
    assert cs["test_2"]["mic_mg_per_l"] == 2.0


# ---------------------------------------------------------------------------
# Test 12: Geographic Aggregation and Wilson Bounds
# ---------------------------------------------------------------------------


def test_geographic_aggregation_and_wilson_bounds():
    """Verify analyze_geography calculates correct country counts and Wilson CI bounds."""
    df = pd.DataFrame(
        {
            "geo_parsed_country": ["USA"] * 50 + ["UK"] * 50,
            "geo_parsed_subregion": ["MA"] * 50 + ["London"] * 50,
            "Resistance phenotype": ["resistant"] * 5 + ["susceptible"] * 45
            + ["resistant"] * 2 + ["susceptible"] * 48,
        }
    )
    cntry_df, sub_df = analyze_geography(df, min_subregion_records=10)
    assert len(cntry_df) == 2
    usa_row = cntry_df[cntry_df["geo_parsed_country"] == "USA"].iloc[0]
    assert usa_row["total_records"] == 50
    assert usa_row["resistant_count"] == 5
    assert usa_row["resistance_percent"] == 10.0
    assert usa_row["resistance_ci_lower_percent"] < 10.0 < usa_row["resistance_ci_upper_percent"]
    assert len(sub_df) == 2


# ---------------------------------------------------------------------------
# Test 13: Scientific Name Preservation Without Silent Merging
# ---------------------------------------------------------------------------


def test_scientific_name_preservation_without_silent_merging():
    """Verify that specific serotypes / taxa are preserved and not silently merged."""
    df = pd.DataFrame(
        {
            "Scientific name": [
                "Escherichia coli",
                "Escherichia coli O25:H19",
                "Escherichia coli H32",
            ],
            "Resistance phenotype": ["susceptible", "resistant", "susceptible"],
        }
    )
    res = calculate_resistance_metrics(df, group_col="Scientific name")
    taxa_names = set(res["Scientific name"].values)
    assert "Escherichia coli O25:H19" in taxa_names
    assert "Escherichia coli H32" in taxa_names
    assert len(res) == 3


# ---------------------------------------------------------------------------
# Test 14: No Phenotype Inference Without Valid Standard Version
# ---------------------------------------------------------------------------


def test_no_phenotype_inference_without_valid_standard_version():
    """Verify that source-reported phenotypes are used directly and not inferred from MIC."""
    # Isolate has low MIC (0.06 mg/L) but source phenotype is 'not defined'
    # Detector must NOT infer 'susceptible' without established standard version
    df = pd.DataFrame(
        {
            "MIC (mg/L)": [0.06],
            "Resistance phenotype": ["not defined"],
            "Testing standard": ["EUCAST"],
        }
    )
    res = calculate_resistance_metrics(df)
    assert res["not_defined_count"].iloc[0] == 1
    assert res["susceptible_count"].iloc[0] == 0
    assert res["interpretable_count"].iloc[0] == 0
    assert np.isnan(res["resistance_proportion"].iloc[0])


# ---------------------------------------------------------------------------
# Test 15: Total Records Cross-Check Across Standards
# ---------------------------------------------------------------------------


def test_total_records_cross_check_across_testing_standards():
    """Verify that sum across testing standards equals overall cohort counts exactly."""
    df = pd.DataFrame(
        {
            "Testing standard": ["CLSI"] * 10 + ["EUCAST"] * 5 + [np.nan] * 2,
            "Resistance phenotype": ["susceptible"] * 8 + ["resistant"] * 2
            + ["susceptible"] * 3 + ["not defined"] * 2
            + ["susceptible"] * 1 + ["resistant"] * 1,
        }
    )
    overall = calculate_resistance_metrics(df)
    by_std = calculate_resistance_metrics(df, group_col="Testing standard")

    assert by_std["total_records"].sum() == overall["total_records"].iloc[0] == 17
    assert by_std["susceptible_count"].sum() == overall["susceptible_count"].iloc[0] == 12
    assert by_std["resistant_count"].sum() == overall["resistant_count"].iloc[0] == 3
    assert by_std["not_defined_count"].sum() == overall["not_defined_count"].iloc[0] == 2


# ---------------------------------------------------------------------------
# Test 16: Disk Diffusion Small Sample Behavior
# ---------------------------------------------------------------------------


def test_disk_diffusion_small_sample_behavior():
    """Verify disk diffusion profiling handles small sample (e.g. n=14) cleanly without mixing with MIC."""
    disk_vals = [30.0, 15.0, 33.0, 28.0, 16.0, 29.0, 6.0, 31.0, 10.0, 11.0, 15.0, 30.0, 30.0, 33.0]
    df = pd.DataFrame({"MIC (mg/L)": [np.nan] * 14, "Disk diffusion (mm)": disk_vals})
    quant = profile_quantitative_measurements(df)

    assert quant["disk_summary"]["available_records"] == 14
    assert quant["disk_summary"]["missing_records"] == 0
    assert quant["mic_summary"]["available_records"] == 0
    assert quant["disk_summary"]["min_diameter_mm"] == 6.0
    assert quant["disk_summary"]["max_diameter_mm"] == 33.0
    assert len(quant["disk_distribution"]) == 10  # 10 distinct zone diameters


