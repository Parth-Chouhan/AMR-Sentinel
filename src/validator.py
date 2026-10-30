"""
src/validator.py
================
Post-hoc data integrity validation for synthetic AMR surveillance datasets.

ALL DATA PROCESSED BY THIS MODULE IS ENTIRELY SYNTHETIC.

This module validates that generated observation DataFrames satisfy:
  - Required schema (columns, dtypes)
  - No duplicate (lab_id, month) pairs
  - n_resistant <= n_tested (for non-missing rows)
  - n_tested >= 1 (for non-missing rows)
  - n_resistant >= 0 (for non-missing rows)
  - scenario column contains only known values
  - Approximate missing rate within tolerance
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import pandas as pd
import numpy as np


# ---------------------------------------------------------------------------
# Validation result
# ---------------------------------------------------------------------------

@dataclass
class ValidationResult:
    """Container for the outcome of a validation run."""

    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def __str__(self) -> str:
        lines = [f"Validation {'PASSED' if self.passed else 'FAILED'}"]
        if self.errors:
            lines.append(f"  Errors ({len(self.errors)}):")
            for e in self.errors:
                lines.append(f"    [ERROR] {e}")
        if self.warnings:
            lines.append(f"  Warnings ({len(self.warnings)}):")
            for w in self.warnings:
                lines.append(f"    [WARN]  {w}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Validator
# ---------------------------------------------------------------------------

REQUIRED_COLUMNS = {"lab_id", "month", "n_tested", "n_resistant", "scenario"}
KNOWN_SCENARIOS = {"stable", "sustained_shift"}


class DataValidator:
    """
    Validates synthetic AMR observation DataFrames produced by
    SyntheticAMRGenerator.

    Parameters
    ----------
    missing_rate_tol : float
        Acceptable absolute deviation between expected and observed
        missing rate fractions when validating missingness.
    """

    def __init__(self, missing_rate_tol: float = 0.05) -> None:
        if not (0.0 <= missing_rate_tol <= 1.0):
            raise ValueError(
                f"missing_rate_tol must be in [0, 1], got {missing_rate_tol}"
            )
        self.missing_rate_tol = missing_rate_tol

    def validate(
        self,
        obs_df: pd.DataFrame,
        expected_missing_rate: float | None = None,
    ) -> ValidationResult:
        """
        Run all validation checks.

        Parameters
        ----------
        obs_df : pd.DataFrame
            Observations from SyntheticAMRGenerator.generate().
        expected_missing_rate : float or None
            If provided, also checks that the observed fraction of
            missing rows is within ``missing_rate_tol`` of this value.

        Returns
        -------
        ValidationResult
        """
        errors: List[str] = []
        warnings: List[str] = []

        self._check_schema(obs_df, errors)

        # Only run content checks if schema is intact
        if not errors:
            self._check_duplicates(obs_df, errors)
            self._check_count_ranges(obs_df, errors)
            self._check_scenarios(obs_df, errors, warnings)
            self._check_month_dtype(obs_df, warnings)
            if expected_missing_rate is not None:
                self._check_missing_rate(obs_df, expected_missing_rate, warnings)

        passed = len(errors) == 0
        return ValidationResult(passed=passed, errors=errors, warnings=warnings)

    # ------------------------------------------------------------------
    # Check methods
    # ------------------------------------------------------------------

    def _check_schema(self, df: pd.DataFrame, errors: List[str]) -> None:
        missing_cols = REQUIRED_COLUMNS - set(df.columns)
        if missing_cols:
            errors.append(f"Missing required columns: {sorted(missing_cols)}")

    def _check_duplicates(self, df: pd.DataFrame, errors: List[str]) -> None:
        dupes = df.duplicated(subset=["lab_id", "month"])
        n_dupes = dupes.sum()
        if n_dupes > 0:
            errors.append(
                f"Found {n_dupes} duplicate (lab_id, month) pairs"
            )

    def _check_count_ranges(self, df: pd.DataFrame, errors: List[str]) -> None:
        """
        For non-missing rows:
          - n_tested >= 1
          - n_resistant >= 0
          - n_resistant <= n_tested
        """
        # Work with rows where neither column is NaN
        valid_mask = df["n_tested"].notna() & df["n_resistant"].notna()
        valid = df[valid_mask].copy()

        if valid.empty:
            errors.append("No non-missing rows found; cannot validate count ranges")
            return

        # Cast to int for comparison (pandas nullable int uses pd.NA not np.nan)
        n_tested = valid["n_tested"].astype(int)
        n_resistant = valid["n_resistant"].astype(int)

        n_zero_denom = (n_tested < 1).sum()
        if n_zero_denom > 0:
            errors.append(
                f"{n_zero_denom} rows have n_tested < 1 (zero or negative denominator)"
            )

        n_neg_num = (n_resistant < 0).sum()
        if n_neg_num > 0:
            errors.append(
                f"{n_neg_num} rows have n_resistant < 0 (impossible count)"
            )

        impossible_mask = n_resistant > n_tested
        n_impossible = impossible_mask.sum()
        if n_impossible > 0:
            errors.append(
                f"{n_impossible} rows have n_resistant > n_tested (impossible proportion)"
            )

    def _check_scenarios(
        self,
        df: pd.DataFrame,
        errors: List[str],
        warnings: List[str],
    ) -> None:
        unknown = set(df["scenario"].dropna().unique()) - KNOWN_SCENARIOS
        if unknown:
            errors.append(f"Unknown scenario values: {unknown}")

    def _check_month_dtype(
        self, df: pd.DataFrame, warnings: List[str]
    ) -> None:
        if not pd.api.types.is_integer_dtype(df["month"]):
            warnings.append(
                f"'month' column has dtype {df['month'].dtype}; expected integer"
            )

    def _check_missing_rate(
        self,
        df: pd.DataFrame,
        expected_rate: float,
        warnings: List[str],
    ) -> None:
        observed_rate = df["n_tested"].isna().mean()
        deviation = abs(observed_rate - expected_rate)
        if deviation > self.missing_rate_tol:
            warnings.append(
                f"Observed missing rate {observed_rate:.3f} deviates from "
                f"expected {expected_rate:.3f} by {deviation:.3f} "
                f"(tolerance {self.missing_rate_tol:.3f})"
            )
