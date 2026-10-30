"""
src/detector_cusum.py
=====================
Laboratory-specific binomial likelihood-ratio CUSUM change-detection engine.

SYNTHETIC DATA NOTICE
---------------------
This module is designed for aggregate AMR surveillance data from synthetic
simulations. All records processed by this module are entirely synthetic.
No real patient records, clinical isolates, or identifiable health data
are used or implied.

Purpose
-------
Investigate whether a sequential, laboratory-specific change detector can
identify sustained increases in antimicrobial resistance more reliably than
a global fixed threshold.

Research Hypothesis
-------------------
A detector that learns each laboratory's baseline and accumulates evidence
of sustained increases may reduce false alerts during stable periods and
detect changes in laboratories whose resistance levels remain below a
global fixed threshold.

Methodology
-----------
1. Historical Calibration Period:
   For each laboratory, historical observations during a predefined baseline
   window (months 0 to calibration_months - 1, default months 0-11) are used
   to estimate the laboratory's baseline resistance probability:

       p0 = sum(r_t) / sum(n_t)  for t in calibration window

   where r_t is the resistant count and n_t is the tested count.
   Future data, true simulation parameters, change points, and scenario labels
   are NEVER accessed or used during calibration or detection.

2. Alternative Hypothesis:
   An upward-change alternative probability is defined as:

       p1 = min(p0 + delta, p_max)

   where delta is an experimental absolute resistance increase (default 0.10).
   This is an experimental engineering parameter, NOT a clinically validated
   outbreak threshold.

3. Binomial Log-Likelihood Ratio:
   For each scored monitoring observation (month >= calibration_months):

       L_t = r_t * log(p1 / p0) + (n_t - r_t) * log((1 - p1) / (1 - p0))

4. Evidence Accumulation (Page's CUSUM):

       S_0 = 0
       S_t = max(0, S_(t-1) + L_t)

5. Alarm Generation:
   An alert is triggered whenever S_t >= h, where h is the alarm threshold.
   The detector records the first signal month for each laboratory and flags
   subsequent exceedances as repeated/sustained alerts.

6. Missing & Invalid Observation Handling:
   - Missing data (NaN): disposition="skipped", cumulative score S_t carries
     forward unchanged (S_t = S_(t-1)), alert=False.
   - Invalid data (n_t <= 0, r_t < 0, r_t > n_t): disposition="invalid",
     S_t carries forward unchanged, alert=False.
   - Insufficient calibration data (< min_calibration_months): disposition="invalid",
     alert=False, explanatory reason provided.

Scientific Safeguards
---------------------
- Ground truth separation: Rejects any DataFrame containing simulation
  metadata columns (p_baseline, delta, change_point, etc.).
- No future data leakage: Baselines use only historical observations;
  monitoring updates strictly sequentially.
- Independent tuning: Threshold h is calibrated on independent simulation
  seeds, frozen before evaluation.
- No claim of automatic superiority: Evaluated empirically against baseline.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Set

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REQUIRED_INPUT_COLUMNS: Set[str] = {"lab_id", "month", "n_tested", "n_resistant"}

FORBIDDEN_GROUND_TRUTH_COLUMNS: Set[str] = {
    "p_baseline",
    "delta",
    "change_point",
    "change_point_month",
    "ground_truth",
    "true_resistance_probability",
}

# Dispositions matching the surveillance framework
DISP_SCORED = "scored"
DISP_SKIPPED = "skipped"
DISP_INVALID = "invalid"

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


@dataclass
class CUSUMDetectorConfig:
    """
    Configuration for the laboratory-specific binomial CUSUM detector.

    Parameters
    ----------
    calibration_months : int
        Number of historical months used for baseline calibration (default 12,
        corresponding to months 0-11). Must be >= 1.
    delta : float
        Target absolute resistance increase for the alternative hypothesis p1 = p0 + delta.
        Default 0.10. Experimental engineering parameter, not clinically validated.
    h : float
        Decision threshold for evidence accumulation (default 8.0).
        An alert is raised when cumulative score S_t >= h.
    min_calibration_months : int
        Minimum number of valid observed months required in the calibration window
        to compute a reliable baseline (default 6).
    p_min : float
        Lower bound clamp for estimated baseline probability to avoid log(0) (default 0.005).
    p_max : float
        Upper bound clamp for baseline and alternative probabilities (default 0.995).
    reset_after_signal : bool
        If True, resets S_t to 0.0 immediately after crossing threshold h.
        If False (default), preserves S_t = max(0, S_(t-1) + L_t) and marks
        subsequent exceedances as sustained alerts.
    """

    calibration_months: int = 12
    delta: float = 0.10
    h: float = 8.0
    min_calibration_months: int = 6
    p_min: float = 0.005
    p_max: float = 0.995
    reset_after_signal: bool = False
    strict_baseline_mode: bool = False
    allow_review_override: bool = False

    def validate(self) -> None:
        """Validate configuration parameters."""
        if self.calibration_months < 1:
            raise ValueError(
                f"calibration_months must be >= 1, got {self.calibration_months}"
            )
        if not (0.0 < self.delta < 1.0):
            raise ValueError(f"delta must be in (0, 1), got {self.delta}")
        if self.h <= 0.0:
            raise ValueError(f"alarm threshold h must be > 0, got {self.h}")
        if self.min_calibration_months < 1:
            raise ValueError(
                f"min_calibration_months must be >= 1, got {self.min_calibration_months}"
            )
        if self.min_calibration_months > self.calibration_months:
            raise ValueError(
                f"min_calibration_months ({self.min_calibration_months}) cannot "
                f"exceed calibration_months ({self.calibration_months})"
            )
        if not (0.0 < self.p_min < self.p_max < 1.0):
            raise ValueError(
                f"Bounds must satisfy 0 < p_min < p_max < 1, "
                f"got p_min={self.p_min}, p_max={self.p_max}"
            )


# ---------------------------------------------------------------------------
# CUSUM Detector
# ---------------------------------------------------------------------------


class CUSUMDetector:
    """
    Laboratory-specific binomial likelihood-ratio CUSUM change detector.

    Learns baseline resistance probability for each laboratory from historical
    calibration observations (months 0 to calibration_months - 1), then
    accumulates log-likelihood ratio evidence of an upward resistance shift.

    Compatible with the AMR Sentinel evaluation framework: outputs all required
    columns (lab_id, month, alert, disposition, reason) plus CUSUM-specific
    diagnostic columns (p0_baseline, p1_alternative, log_likelihood_ratio,
    cusum_score, threshold, is_first_signal, signal_month).
    """

    def __init__(self, config: Optional[CUSUMDetectorConfig] = None) -> None:
        if config is None:
            config = CUSUMDetectorConfig()
        config.validate()
        self.config = config

    def detect(
        self,
        obs_df: pd.DataFrame,
        external_baselines: Optional[Dict[str, any]] = None,
    ) -> pd.DataFrame:
        """
        Run the CUSUM detector on an observation DataFrame.

        Parameters
        ----------
        obs_df : pd.DataFrame
            Surveillance records with columns: lab_id, month, n_tested, n_resistant.
            Missing values (NaN) and invalid rows are handled gracefully.
            Ground-truth columns are strictly forbidden.
        external_baselines : Optional[Dict[str, BaselineResult]], optional
            Pre-computed baseline assessments from BaselineIntegrityEngine.
            Only laboratories with integrity_status == ACCEPTED (or is_usable_for_monitoring == True)
            will be initialized for monitoring. Laboratories marked REVIEW or REJECTED
            will have disposition='invalid' with explanatory diagnostic reasons.
            If None (default), internal calibration is performed for backward compatibility.

        Returns
        -------
        pd.DataFrame
            Scored records containing:
            - lab_id, month, n_tested, n_resistant
            - observed_proportion
            - p0_baseline, p1_alternative
            - log_likelihood_ratio, cusum_score, threshold
            - alert, disposition, reason
            - is_first_signal, signal_month
        """
        self._check_required_columns(obs_df)
        self._check_no_ground_truth_columns(obs_df)

        if obs_df.empty:
            return pd.DataFrame(
                columns=[
                    "lab_id",
                    "month",
                    "n_tested",
                    "n_resistant",
                    "observed_proportion",
                    "p0_baseline",
                    "p1_alternative",
                    "log_likelihood_ratio",
                    "cusum_score",
                    "threshold",
                    "alert",
                    "disposition",
                    "reason",
                    "is_first_signal",
                    "signal_month",
                ]
            )

        df = obs_df.copy()
        df["_orig_order"] = np.arange(len(df))

        # Phase 1: Calibrate baseline probabilities per laboratory
        if self.config.strict_baseline_mode and external_baselines is None:
            raise ValueError(
                "CUSUMDetector: strict_baseline_mode=True requires pre-validated external_baselines "
                "from BaselineIntegrityEngine. Unscreened legacy calibration is disallowed in strict mode."
            )

        if external_baselines is not None:
            baselines = self._convert_external_baselines(external_baselines)
        else:
            baselines = self._estimate_baselines(df)

        # Phase 2: Sequential scoring per laboratory
        results_list: List[dict] = []
        for lab_id, lab_group in df.groupby("lab_id", sort=False):
            lab_results = self._process_laboratory(lab_group, baselines.get(lab_id))
            results_list.extend(lab_results)

        res_df = pd.DataFrame(results_list)
        # Restore original DataFrame row ordering
        res_df = res_df.sort_values("_orig_order").drop(columns=["_orig_order"]).reset_index(drop=True)
        return res_df

    # ------------------------------------------------------------------
    # Baseline calibration
    # ------------------------------------------------------------------

    def _estimate_baselines(self, df: pd.DataFrame) -> Dict[str, Optional[dict]]:
        """
        Estimate historical baseline resistance probability p0 for each laboratory.

        Uses observations where month < calibration_months.
        Returns a dict: lab_id -> dict with keys {"p0", "p1", "n_calib_obs", "total_tested", "total_resistant"}
        or None if insufficient calibration data.
        """
        baselines: Dict[str, Optional[dict]] = {}
        calib_cutoff = self.config.calibration_months
        min_months = self.config.min_calibration_months

        for lab_id, group in df.groupby("lab_id"):
            calib_rows = group[group["month"] < calib_cutoff]

            valid_tested: List[int] = []
            valid_resistant: List[int] = []

            for _, row in calib_rows.iterrows():
                nt_raw = row["n_tested"]
                nr_raw = row["n_resistant"]
                if _is_missing(nt_raw) or _is_missing(nr_raw):
                    continue
                try:
                    nt = int(nt_raw)
                    nr = int(nr_raw)
                except (ValueError, TypeError):
                    continue
                if nt > 0 and 0 <= nr <= nt:
                    valid_tested.append(nt)
                    valid_resistant.append(nr)

            if len(valid_tested) < min_months or sum(valid_tested) == 0:
                baselines[lab_id] = None
            else:
                total_n = sum(valid_tested)
                total_r = sum(valid_resistant)
                p0_raw = total_r / total_n
                # Clamp p0 to safe numerical range
                p0 = max(self.config.p_min, min(p0_raw, self.config.p_max))
                # Target alternative: p1 = p0 + delta
                p1 = min(p0 + self.config.delta, self.config.p_max)
                if p1 <= p0:
                    p1 = min(1.0 - 1e-4, p0 + 1e-4)

                baselines[lab_id] = {
                    "p0": p0,
                    "p1": p1,
                    "n_calib_obs": len(valid_tested),
                    "total_tested": total_n,
                    "total_resistant": total_r,
                }

        return baselines

    def _convert_external_baselines(
        self, external_baselines: Dict[str, any]
    ) -> Dict[str, Optional[dict]]:
        """
        Convert structured BaselineResult objects into CUSUM calibration dicts.

        Enforces security rule: only ACCEPTED (or approved override) baselines enter monitoring.
        """
        converted: Dict[str, Optional[dict]] = {}
        for lab_id, b_res in external_baselines.items():
            # Check usability and status
            status = getattr(b_res, "integrity_status", None)
            status_val = status.value if hasattr(status, "value") else str(status)
            is_usable = getattr(b_res, "is_usable_for_monitoring", False)
            p0 = getattr(b_res, "baseline_probability", None)

            # Override condition
            if status_val == "REVIEW" and self.config.allow_review_override:
                is_usable = True

            if not is_usable or p0 is None or np.isnan(p0):
                converted[lab_id] = None
            else:
                p0_clamped = max(self.config.p_min, min(float(p0), self.config.p_max))
                p1 = min(p0_clamped + self.config.delta, self.config.p_max)
                if p1 <= p0_clamped:
                    p1 = min(1.0 - 1e-4, p0_clamped + 1e-4)

                converted[lab_id] = {
                    "p0": p0_clamped,
                    "p1": p1,
                    "n_calib_obs": getattr(b_res, "valid_observations", 12),
                    "total_tested": getattr(b_res, "total_tested", 0),
                    "total_resistant": getattr(b_res, "total_resistant", 0),
                }
        return converted

    # ------------------------------------------------------------------
    # Sequential processing per laboratory
    # ------------------------------------------------------------------

    def _process_laboratory(
        self,
        lab_df: pd.DataFrame,
        baseline_info: Optional[dict],
    ) -> List[dict]:
        """Process time series of observations for a single laboratory."""
        records: List[dict] = []
        calib_cutoff = self.config.calibration_months
        h = self.config.h

        # Sort chronologically by month
        sorted_lab = lab_df.sort_values("month")

        s_score = 0.0
        has_signaled = False
        first_signal_month: Optional[int] = None

        for _, row in sorted_lab.iterrows():
            orig_order = row["_orig_order"]
            lab_id = row["lab_id"]
            month = int(row["month"])
            nt_raw = row["n_tested"]
            nr_raw = row["n_resistant"]

            res = {
                "_orig_order": orig_order,
                "lab_id": lab_id,
                "month": month,
                "n_tested": nt_raw,
                "n_resistant": nr_raw,
                "observed_proportion": np.nan,
                "p0_baseline": baseline_info["p0"] if baseline_info else np.nan,
                "p1_alternative": baseline_info["p1"] if baseline_info else np.nan,
                "log_likelihood_ratio": np.nan,
                "cusum_score": s_score if month >= calib_cutoff else 0.0,
                "threshold": h,
                "alert": False,
                "disposition": DISP_SKIPPED,
                "reason": "",
                "is_first_signal": False,
                "signal_month": first_signal_month,
            }

            # 1. Missing data check
            if _is_missing(nt_raw) or _is_missing(nr_raw):
                res["disposition"] = DISP_SKIPPED
                res["reason"] = "missing data: n_tested or n_resistant is NaN"
                records.append(res)
                continue

            # 2. Type validation
            try:
                nt = int(nt_raw)
                nr = int(nr_raw)
            except (ValueError, TypeError) as exc:
                res["disposition"] = DISP_INVALID
                res["reason"] = f"type conversion error: {exc}"
                records.append(res)
                continue

            # 3. Denominator / numerator validity checks
            if nt == 0:
                res["disposition"] = DISP_INVALID
                res["reason"] = "invalid data: zero denominator (n_tested == 0)"
                records.append(res)
                continue

            if nt < 0:
                res["disposition"] = DISP_INVALID
                res["reason"] = f"invalid data: negative denominator (n_tested={nt})"
                records.append(res)
                continue

            if nr < 0:
                res["disposition"] = DISP_INVALID
                res["reason"] = f"invalid data: negative resistant count (n_resistant={nr})"
                records.append(res)
                continue

            if nr > nt:
                res["disposition"] = DISP_INVALID
                res["reason"] = (
                    f"invalid data: resistant count exceeds tested count "
                    f"(n_resistant={nr} > n_tested={nt})"
                )
                records.append(res)
                continue

            # Valid observed counts
            prop = nr / nt
            res["observed_proportion"] = prop

            # 4. Check baseline availability
            if baseline_info is None:
                res["disposition"] = DISP_INVALID
                res["reason"] = (
                    "insufficient calibration data: fewer than min_calibration_months "
                    f"valid observations ({self.config.min_calibration_months} required)"
                )
                records.append(res)
                continue

            p0 = baseline_info["p0"]
            p1 = baseline_info["p1"]

            # 5. Calibration phase (months 0 to calibration_months - 1)
            if month < calib_cutoff:
                res["disposition"] = DISP_SCORED
                res["cusum_score"] = 0.0
                res["log_likelihood_ratio"] = 0.0
                res["alert"] = False
                res["reason"] = (
                    f"historical calibration period (month {month} < {calib_cutoff})"
                )
                records.append(res)
                continue

            # 6. Active monitoring phase (month >= calibration_months)
            llr = self._calculate_llr(nr, nt, p0, p1)
            s_score = max(0.0, s_score + llr)

            res["log_likelihood_ratio"] = llr
            res["cusum_score"] = s_score
            res["disposition"] = DISP_SCORED

            if s_score >= h:
                res["alert"] = True
                if not has_signaled:
                    has_signaled = True
                    first_signal_month = month
                    res["is_first_signal"] = True
                    res["signal_month"] = first_signal_month
                    res["reason"] = (
                        f"CUSUM signal: cumulative score {s_score:.3f} >= threshold {h:.3f} "
                        f"(first detection at month {month})"
                    )
                else:
                    res["is_first_signal"] = False
                    res["signal_month"] = first_signal_month
                    res["reason"] = (
                        f"CUSUM sustained signal: cumulative score {s_score:.3f} >= threshold {h:.3f} "
                        f"(initial signal at month {first_signal_month})"
                    )

                if self.config.reset_after_signal:
                    s_score = 0.0
            else:
                res["alert"] = False
                res["reason"] = ""

            records.append(res)

        return records

    # ------------------------------------------------------------------
    # Likelihood ratio calculation
    # ------------------------------------------------------------------

    @staticmethod
    def _calculate_llr(r: int, n: int, p0: float, p1: float) -> float:
        """
        Binomial log-likelihood ratio for r resistant isolates out of n tested.

            L_t = r * log(p1 / p0) + (n - r) * log((1 - p1) / (1 - p0))
        """
        term1 = r * math.log(p1 / p0)
        term2 = (n - r) * math.log((1.0 - p1) / (1.0 - p0))
        return term1 + term2

    # ------------------------------------------------------------------
    # Column checks
    # ------------------------------------------------------------------

    def _check_required_columns(self, df: pd.DataFrame) -> None:
        missing = REQUIRED_INPUT_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(
                f"CUSUMDetector: missing required input columns: {sorted(missing)}"
            )

    def _check_no_ground_truth_columns(self, df: pd.DataFrame) -> None:
        found = FORBIDDEN_GROUND_TRUTH_COLUMNS.intersection(set(df.columns))
        if found:
            raise ValueError(
                f"CUSUMDetector: ground-truth columns must NOT be passed "
                f"as detector input: {sorted(found)}"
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

