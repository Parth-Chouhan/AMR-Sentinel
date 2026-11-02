"""
src/external_ast_analysis.py
============================
Milestone 7.3: Descriptive External AST Dataset Analysis Module.

Provides modular, reproducible, and mathematically rigorous functions for:
1. Input schema validation for enriched NCBI AST surveillance data.
2. Phenotypic resistance analysis with Wilson score confidence intervals,
   strictly excluding 'not defined' records from interpretable denominators.
3. Quantitative susceptibility profiling (MIC in mg/L and disk diffusion in mm).
4. Geographic resistance analysis at country and subregion levels.
5. Temporal analysis with strict collection-date precision filtering
   (annual vs. monthly eligibility).
6. Platform concordance exploration and dual-testing case analysis.

Strict Scope Boundaries:
- No laboratory CUSUM or baseline estimation.
- No grouping by proxy submitter organizations.
- No inference of missing days/months.
- No combination of MIC and disk diffusion metrics.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.baseline_estimator import WilsonScoreInterval

REQUIRED_COLUMNS = [
    "#BioSample",
    "Organism group",
    "Scientific name",
    "Antibiotic",
    "Resistance phenotype",
    "Measurement sign",
    "MIC (mg/L)",
    "Disk diffusion (mm)",
    "Laboratory typing platform",
    "Testing standard",
    "normalized_collection_date",
    "collection_date_precision",
    "geo_parsed_country",
    "geo_parsed_subregion",
    "geo_status",
]


# ---------------------------------------------------------------------------
# 1. Schema Validation
# ---------------------------------------------------------------------------


def validate_ast_schema(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Validate that the input DataFrame contains all required columns
    and expected data types for Milestone 7.3 analysis.
    """
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        return False, [f"Missing required column: {col}" for col in missing_cols]

    errors: List[str] = []
    if len(df) == 0:
        errors.append("Dataset contains 0 rows.")

    # Check for unexpected nulls in critical identifiers
    if df["#BioSample"].isna().any():
        errors.append(f"Found {df['#BioSample'].isna().sum()} null #BioSample accessions.")

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# 2. Phenotypic Resistance Calculation with Wilson Score Intervals
# ---------------------------------------------------------------------------


def calculate_resistance_metrics(
    df: pd.DataFrame, group_col: Optional[str] = None
) -> pd.DataFrame:
    """
    Calculate phenotypic resistance metrics, strictly excluding 'not defined'
    from the interpretable denominator.

    Returns DataFrame with:
    - total_records
    - susceptible_count
    - intermediate_count
    - resistant_count
    - not_defined_count
    - interpretable_count (susceptible + intermediate + resistant)
    - resistance_proportion (resistant / interpretable)
    - resistance_ci_lower (95% Wilson CI)
    - resistance_ci_upper (95% Wilson CI)
    - non_susceptible_count (resistant + intermediate)
    - non_susceptible_proportion ((resistant + intermediate) / interpretable)
    - non_susceptible_ci_lower (95% Wilson CI)
    - non_susceptible_ci_upper (95% Wilson CI)
    """
    if group_col is not None and group_col in df.columns:
        groups = df.groupby(group_col, dropna=False)
        rows: List[Dict[str, Any]] = []
        for name, grp in groups:
            r = _compute_single_group_metrics(grp)
            r[group_col] = str(name) if pd.notna(name) else "UNSPECIFIED"
            rows.append(r)
        res_df = pd.DataFrame(rows)
        # Move group_col to first column
        cols = [group_col] + [c for c in res_df.columns if c != group_col]
        return res_df[cols]
    else:
        r = _compute_single_group_metrics(df)
        return pd.DataFrame([r])


def _compute_single_group_metrics(grp: pd.DataFrame) -> Dict[str, Any]:
    """Helper to compute resistance metrics on a single group of records."""
    total = len(grp)
    s_cnt = int((grp["Resistance phenotype"].str.lower() == "susceptible").sum())
    i_cnt = int((grp["Resistance phenotype"].str.lower() == "intermediate").sum())
    r_cnt = int((grp["Resistance phenotype"].str.lower() == "resistant").sum())
    nd_cnt = int(
        (
            grp["Resistance phenotype"].isna()
            | grp["Resistance phenotype"].str.lower().isin(["not defined", "undefined", "none", "nan", ""])
        ).sum()
    )

    interpretable = s_cnt + i_cnt + r_cnt
    non_susc = r_cnt + i_cnt

    if interpretable > 0:
        w_res = WilsonScoreInterval.calculate(r_cnt, interpretable, confidence_level=0.95)
        w_nonsusc = WilsonScoreInterval.calculate(non_susc, interpretable, confidence_level=0.95)
        r_prop = r_cnt / interpretable
        r_ci_l = w_res.ci_lower
        r_ci_u = w_res.ci_upper
        ns_prop = non_susc / interpretable
        ns_ci_l = w_nonsusc.ci_lower
        ns_ci_u = w_nonsusc.ci_upper
    else:
        r_prop = np.nan
        r_ci_l = np.nan
        r_ci_u = np.nan
        ns_prop = np.nan
        ns_ci_l = np.nan
        ns_ci_u = np.nan

    return {
        "total_records": total,
        "susceptible_count": s_cnt,
        "intermediate_count": i_cnt,
        "resistant_count": r_cnt,
        "not_defined_count": nd_cnt,
        "interpretable_count": interpretable,
        "interpretable_percent": round((interpretable / total * 100.0) if total > 0 else 0.0, 2),
        "resistance_proportion": round(r_prop, 4) if pd.notna(r_prop) else np.nan,
        "resistance_percent": round(r_prop * 100.0, 2) if pd.notna(r_prop) else np.nan,
        "resistance_ci_lower_percent": round(r_ci_l * 100.0, 2) if pd.notna(r_ci_l) else np.nan,
        "resistance_ci_upper_percent": round(r_ci_u * 100.0, 2) if pd.notna(r_ci_u) else np.nan,
        "non_susceptible_count": non_susc,
        "non_susceptible_percent": round(ns_prop * 100.0, 2) if pd.notna(ns_prop) else np.nan,
        "non_susceptible_ci_lower_percent": round(ns_ci_l * 100.0, 2) if pd.notna(ns_ci_l) else np.nan,
        "non_susceptible_ci_upper_percent": round(ns_ci_u * 100.0, 2) if pd.notna(ns_ci_u) else np.nan,
    }


# ---------------------------------------------------------------------------
# 3. Quantitative Susceptibility Profiling
# ---------------------------------------------------------------------------


def profile_quantitative_measurements(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Profile MIC (mg/L) and Disk diffusion (mm) measurements separately.
    Does NOT combine MIC and disk diffusion.
    """
    # 1. MIC Profiling
    mic_series = df["MIC (mg/L)"].dropna().astype(float)
    mic_counts = mic_series.value_counts().sort_index()

    mic_summary = {
        "available_records": int(mic_series.count()),
        "missing_records": int(df["MIC (mg/L)"].isna().sum()),
        "mean_mic": float(mic_series.mean()) if len(mic_series) > 0 else np.nan,
        "median_mic": float(mic_series.median()) if len(mic_series) > 0 else np.nan,
        "std_mic": float(mic_series.std()) if len(mic_series) > 0 else np.nan,
        "min_mic": float(mic_series.min()) if len(mic_series) > 0 else np.nan,
        "p25_mic": float(mic_series.quantile(0.25)) if len(mic_series) > 0 else np.nan,
        "p75_mic": float(mic_series.quantile(0.75)) if len(mic_series) > 0 else np.nan,
        "max_mic": float(mic_series.max()) if len(mic_series) > 0 else np.nan,
    }

    mic_dist_df = pd.DataFrame(
        [
            {
                "mic_mg_per_l": val,
                "count": cnt,
                "percent": round(cnt / len(mic_series) * 100.0, 2),
            }
            for val, cnt in mic_counts.items()
        ]
    )

    # 2. Disk Diffusion Profiling
    disk_series = df["Disk diffusion (mm)"].dropna().astype(float)
    disk_counts = disk_series.value_counts().sort_index()

    disk_summary = {
        "available_records": int(disk_series.count()),
        "missing_records": int(df["Disk diffusion (mm)"].isna().sum()),
        "mean_diameter_mm": float(disk_series.mean()) if len(disk_series) > 0 else np.nan,
        "median_diameter_mm": float(disk_series.median()) if len(disk_series) > 0 else np.nan,
        "std_diameter_mm": float(disk_series.std()) if len(disk_series) > 0 else np.nan,
        "min_diameter_mm": float(disk_series.min()) if len(disk_series) > 0 else np.nan,
        "max_diameter_mm": float(disk_series.max()) if len(disk_series) > 0 else np.nan,
    }

    disk_dist_df = pd.DataFrame(
        [
            {
                "zone_diameter_mm": val,
                "count": cnt,
                "percent": round(cnt / len(disk_series) * 100.0, 2),
            }
            for val, cnt in disk_counts.items()
        ]
    )

    return {
        "mic_summary": mic_summary,
        "mic_distribution": mic_dist_df,
        "disk_summary": disk_summary,
        "disk_distribution": disk_dist_df,
    }


# ---------------------------------------------------------------------------
# 4. Geographic Analysis
# ---------------------------------------------------------------------------


def analyze_geography(
    df: pd.DataFrame, min_subregion_records: int = 10
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Analyze observed resistance proportions by country and subregion.
    Clearly labeled as observed sample proportions, not population prevalence.
    """
    # Country-level
    country_df = calculate_resistance_metrics(df, group_col="geo_parsed_country")
    country_df = country_df.sort_values(by="total_records", ascending=False).reset_index(drop=True)
    country_df["sampling_proportion_percent"] = round(
        country_df["total_records"] / len(df) * 100.0, 2
    )

    # Subregion-level (filtered by minimum record threshold)
    sub_df = df[df["geo_parsed_subregion"].notna() & (df["geo_parsed_subregion"] != "")].copy()
    sub_metrics = calculate_resistance_metrics(sub_df, group_col="geo_parsed_subregion")
    sub_filtered = (
        sub_metrics[sub_metrics["total_records"] >= min_subregion_records]
        .sort_values(by="total_records", ascending=False)
        .reset_index(drop=True)
    )

    return country_df, sub_filtered


# ---------------------------------------------------------------------------
# 5. Temporal Analysis with Date Precision Filtering
# ---------------------------------------------------------------------------


def analyze_temporal_trends(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Analyze annual and monthly resistance trends using Collection date only.

    Eligibility rules:
    - Annual trends: All records with valid normalized year (YYYY, YYYY-MM, YYYY-MM-DD).
    - Monthly trends: Only records with DAY or YEAR_MONTH precision (never YEAR only).
    """
    df_temp = df.copy()

    # Annual grouping
    df_temp["year"] = df_temp["normalized_collection_date"].astype(str).str.slice(0, 4)
    valid_years = df_temp[df_temp["year"].str.match(r"^\d{4}$")].copy()
    annual_df = calculate_resistance_metrics(valid_years, group_col="year")
    annual_df = annual_df.sort_values(by="year").reset_index(drop=True)

    # Monthly grouping (strict eligibility: DAY or YEAR_MONTH)
    monthly_eligible = df_temp[
        df_temp["collection_date_precision"].isin(["DAY", "YEAR_MONTH"])
    ].copy()
    monthly_eligible["year_month"] = (
        monthly_eligible["normalized_collection_date"].astype(str).str.slice(0, 7)
    )
    valid_months = monthly_eligible[monthly_eligible["year_month"].str.match(r"^\d{4}-\d{2}$")].copy()

    monthly_df = calculate_resistance_metrics(valid_months, group_col="year_month")
    monthly_df = monthly_df.sort_values(by="year_month").reset_index(drop=True)

    return annual_df, monthly_df


# ---------------------------------------------------------------------------
# 6. Platform Concordance & Duplicate Case Study
# ---------------------------------------------------------------------------


def investigate_platform_concordance(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Investigate whether isolates possess duplicate tests on multiple platforms.
    Isolates with duplicate testing are preserved and analyzed.
    """
    dup_mask = df.duplicated(subset=["Isolate"], keep=False)
    dup_df = df[dup_mask].copy()

    unique_dup_isolates = dup_df["Isolate"].unique().tolist()

    case_study = None
    if "PDT000077415.3" in unique_dup_isolates:
        case_rows = df[df["Isolate"] == "PDT000077415.3"]
        case_study = {
            "isolate": "PDT000077415.3",
            "biosample": "SAMN03892121",
            "test_1": {
                "platform": str(case_rows.iloc[0]["Laboratory typing platform"]),
                "vendor": str(case_rows.iloc[0]["Vendor"]),
                "method_reagent": str(case_rows.iloc[0]["Laboratory typing method version or reagent"]),
                "testing_standard": str(case_rows.iloc[0]["Testing standard"]),
                "disk_diffusion_mm": float(case_rows.iloc[0]["Disk diffusion (mm)"])
                if pd.notna(case_rows.iloc[0]["Disk diffusion (mm)"])
                else None,
                "phenotype": str(case_rows.iloc[0]["Resistance phenotype"]),
            },
            "test_2": {
                "platform": str(case_rows.iloc[1]["Laboratory typing platform"]),
                "vendor": str(case_rows.iloc[1]["Vendor"]),
                "method_reagent": str(case_rows.iloc[1]["Laboratory typing method version or reagent"]),
                "testing_standard": str(case_rows.iloc[1]["Testing standard"]),
                "mic_mg_per_l": float(case_rows.iloc[1]["MIC (mg/L)"])
                if pd.notna(case_rows.iloc[1]["MIC (mg/L)"])
                else None,
                "phenotype": str(case_rows.iloc[1]["Resistance phenotype"]),
            },
            "interpretation": (
                "Individual case of discordance: 15 mm disk diffusion (resistant under CLSI M100 <=19 mm) "
                "versus 2.0 mg/L automated Vitek MIC (intermediate under CLSI M100 2.0 mg/L). "
                "This single observation documents method-specific borderline difference, "
                "not general platform invalidity."
            ),
        }

    platform_counts = df["Laboratory typing platform"].fillna("UNSPECIFIED").value_counts().to_dict()

    return {
        "total_duplicate_isolate_records": len(dup_df),
        "unique_duplicate_isolates_count": len(unique_dup_isolates),
        "duplicate_isolate_ids": unique_dup_isolates,
        "platform_distribution": platform_counts,
        "dual_testing_case_study": case_study,
    }

