"""
src/detector_threshold.py
==========================
Fixed-threshold baseline detector for aggregate AMR surveillance data.

SYNTHETIC DATA NOTICE
---------------------
This module is designed for use with entirely synthetic surveillance records.
No real patient data is processed or implied.

Purpose
-------
This is a deliberately simple baseline detector for comparison purposes.
It applies a fixed, configurable resistance-proportion threshold to
observed monthly aggregate counts from synthetic laboratories.

A threshold crossing is flagged when:

    observed_proportion = n_resistant / n_tested  >=  threshold

This detector is intentionally naive. It:
  - Has no memory of previous observations (no CUSUM, no time series)
  - Uses a single global threshold for all laboratories
  - Makes no adjustment for laboratory volume, prior rates, or uncertainty

The threshold parameter is an experimental engineering parameter.
It has NOT been clinically validated and does NOT represent a
clinically or epidemiologically meaningful warning level.

A threshold crossing does NOT indicate a confirmed outbreak or a
clinically significant increase in antimicrobial resistance.

Ground-truth separation
-----------------------
This detector accepts only observed surveillance columns:
    lab_id, month, n_tested, n_resistant
It NEVER uses simulation metadata (change-point, delta, p_baseline,
or any other ground-truth field) as input.

Missing and invalid data handling
----------------------------------
Rows are classified into one of three dispositions BEFORE scoring:

  SCORED    : n_tested >= 1 and n_resistant is not NaN and
              0 <= n_resistant <= n_tested
  SKIPPED   : n_tested is NaN or n_resistant is NaN
              → reason: "missing data"
  INVALID   : n_tested == 0 → "zero denominator"
              n_tested < 0  → "negative denominator"
              n_resistant < 0 → "negative resistant count"
              n_resistant > n_tested → "resistant count exceeds tested count"

SKIPPED and INVALID rows are included in the result with
alert=False and an explanatory reason. They are never silently ignored.

Determinism
-----------
The detector is deterministic: given the same input DataFrame and the
same threshold, it always produces the same output. There is no
randomness in the scoring step.

Output schema
-------------
Each row in the result DataFrame corresponds to one input row:

  lab_id              : str   — laboratory identifier
  month               : int   — month index (0-based)
  n_tested            : float — denominator (as received)
  n_resistant         : float — numerator (as received)
  observed_proportion : float — n_resistant / n_tested, or NaN if not scored
  threshold           : float — configured threshold (constant)
  alert               : bool  — True if observed_proportion >= threshold
  disposition         : str   — 'scored', 'skipped', or 'invalid'
  reason              : str   — explanation (empty string if scored and no alert)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REQUIRED_INPUT_COLUMNS: set[str] = {"lab_id", "month", "n_tested", "n_resistant"}

# Disposition labels
DISP_SCORED = "scored"
DISP_SKIPPED = "skipped"
DISP_INVALID = "invalid"

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


@dataclass
class ThresholdDetectorConfig:
    """
    Configuration for the fixed-threshold baseline detector.

    Parameters
    ----------
    threshold : float
        Resistance-proportion threshold in (0, 1].
        An observed proportion >= threshold triggers an alert.

        IMPORTANT: This is an experimental engineering parameter chosen
        to evaluate detector sensitivity in synthetic simulations.
        It has not been clinically validated and does not represent a
        clinically or epidemiologically meaningful warning level.

    Raises
    ------
    ValueError
        If threshold is not in (0, 1].
    """

    threshold: float = 0.30

    def validate(self) -> None:
        if not (0.0 < self.threshold <= 1.0):
            raise ValueError(
                f"threshold must be in (0, 1], got {self.threshold}. "
                "This is an experimental engineering parameter."
            )


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------


class FixedThresholdDetector:
    """
    Fixed-threshold baseline detector for synthetic aggregate AMR surveillance.

    This is a deliberately simple baseline. It compares each monthly
    observed resistance proportion to a single configurable threshold.
    It has no memory of prior observations and makes no uncertainty
    adjustment.

    This detector is intended as a comparison baseline. It is NOT the
    proposed surveillance method and does NOT imply clinical validity.

    Parameters
    ----------
    config : ThresholdDetectorConfig
        Detector configuration. Call config.validate() before passing.

    Usage
    -----
    >>> cfg = ThresholdDetectorConfig(threshold=0.30)
    >>> cfg.validate()
    >>> det = FixedThresholdDetector(cfg)
    >>> results = det.detect(obs_df)

    Input columns required
    ----------------------
    lab_id, month, n_tested, n_resistant
    (The 'scenario' column, if present, is passed through but never used
    for scoring. Ground-truth columns must never be passed.)
    """

    def __init__(self, config: ThresholdDetectorConfig) -> None:
        config.validate()
        self.config = config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def detect(self, obs_df: pd.DataFrame) -> pd.DataFrame:
        """
        Run the fixed-threshold detector on an observation DataFrame.

        Parameters
        ----------
        obs_df : pd.DataFrame
            Surveillance records. Must contain at minimum:
            lab_id, month, n_tested, n_resistant.
            Missing values (NaN) are handled explicitly (skipped).
            Ground-truth columns (p_baseline, delta, change_point,
            change_point_month, etc.) must NOT be present or used.

        Returns
        -------
        pd.DataFrame
            One row per input row with columns:
            lab_id, month, n_tested, n_resistant,
            observed_proportion, threshold, alert, disposition, reason.

        Raises
        ------
        ValueError
            If required input columns are missing.
        """
        self._check_required_columns(obs_df)
        self._check_no_ground_truth_columns(obs_df)

        records: List[dict] = []
        thr = self.config.threshold

        for _, row in obs_df.iterrows():
            lab_id = row["lab_id"]
            month = row["month"]
            n_tested_raw = row["n_tested"]
            n_resistant_raw = row["n_resistant"]

            result = self._score_row(
                lab_id=lab_id,
                month=month,
                n_tested_raw=n_tested_raw,
                n_resistant_raw=n_resistant_raw,
                threshold=thr,
            )
            records.append(result)

        return pd.DataFrame(records)

    # ------------------------------------------------------------------
    # Internal scoring
    # ------------------------------------------------------------------

    def _score_row(
        self,
        lab_id: str,
        month: int,
        n_tested_raw,
        n_resistant_raw,
        threshold: float,
    ) -> dict:
        """
        Classify and score a single observation row.

        Returns a dict representing one result row.
        """
        base = {
            "lab_id": lab_id,
            "month": int(month),
            "n_tested": n_tested_raw,
            "n_resistant": n_resistant_raw,
            "observed_proportion": np.nan,
            "threshold": threshold,
            "alert": False,
            "disposition": DISP_SKIPPED,
            "reason": "",
        }

        # -- Check for missing data --
        n_tested_missing = _is_missing(n_tested_raw)
        n_resistant_missing = _is_missing(n_resistant_raw)

        if n_tested_missing or n_resistant_missing:
            base["disposition"] = DISP_SKIPPED
            base["reason"] = "missing data: n_tested or n_resistant is NaN"
            return base

        # Both values present — convert to Python int for arithmetic
        try:
            n_tested = int(n_tested_raw)
            n_resistant = int(n_resistant_raw)
        except (ValueError, TypeError) as exc:
            base["disposition"] = DISP_INVALID
            base["reason"] = f"type conversion error: {exc}"
            return base

        # -- Validate denominator --
        if n_tested == 0:
            base["disposition"] = DISP_INVALID
            base["reason"] = "invalid data: zero denominator (n_tested == 0)"
            return base

        if n_tested < 0:
            base["disposition"] = DISP_INVALID
            base["reason"] = f"invalid data: negative denominator (n_tested={n_tested})"
            return base

        # -- Validate numerator --
        if n_resistant < 0:
            base["disposition"] = DISP_INVALID
            base["reason"] = (
                f"invalid data: negative resistant count (n_resistant={n_resistant})"
            )
            return base

        if n_resistant > n_tested:
            base["disposition"] = DISP_INVALID
            base["reason"] = (
                f"invalid data: resistant count exceeds tested count "
                f"(n_resistant={n_resistant} > n_tested={n_tested})"
            )
            return base

        # -- Score the row --
        prop = n_resistant / n_tested
        alert = bool(prop >= threshold)

        reason = ""
        if alert:
            reason = (
                f"observed proportion {prop:.4f} >= threshold {threshold:.4f} "
                f"[experimental threshold crossing — not a confirmed outbreak]"
            )

        base.update(
            {
                "observed_proportion": prop,
                "alert": alert,
                "disposition": DISP_SCORED,
                "reason": reason,
            }
        )
        return base

    # ------------------------------------------------------------------
    # Column validation helpers
    # ------------------------------------------------------------------

    def _check_required_columns(self, df: pd.DataFrame) -> None:
        missing = REQUIRED_INPUT_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(
                f"FixedThresholdDetector: missing required input columns: "
                f"{sorted(missing)}"
            )

    def _check_no_ground_truth_columns(self, df: pd.DataFrame) -> None:
        """
        Warn if any known ground-truth column names are present.

        This is a safeguard against accidentally passing simulation
        metadata into the detector.
        """
        forbidden = {
            "p_baseline",
            "delta",
            "change_point",
            "change_point_month",
            "ground_truth",
            "true_resistance_probability",
        }
        found = forbidden.intersection(set(df.columns))
        if found:
            raise ValueError(
                f"FixedThresholdDetector: ground-truth columns must NOT be "
                f"passed as detector input: {sorted(found)}"
            )


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------


def _is_missing(value) -> bool:
    """Return True if value is NaN, pd.NA, or None."""
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False
