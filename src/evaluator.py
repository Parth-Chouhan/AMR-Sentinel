"""
src/evaluator.py
================
Evaluation framework for the fixed-threshold baseline detector.

ALL DATA IN THIS MODULE IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied.

Purpose
-------
This module compares detector outputs against simulation ground truth
AFTER detection is complete.  Ground truth (change_point, delta, p_baseline)
is NEVER accessible to the detector itself.

Units of analysis
-----------------
Two distinct units are tracked:

  laboratory-month observation
      A single (lab_id, month) row in the detection result.
      Used for: false-alert rate, alert rate, coverage statistics.

  laboratory-level change-detection event
      For each laboratory in the sustained-shift scenario, the detector
      either produces at least one alert in the post-shift window or it
      does not.  A single "first alert" after the change-point constitutes
      one detection event per laboratory — repeated alerts in subsequent
      months do NOT constitute additional detections of the same shift.
      Used for: sensitivity, detection delay, missed-shift rate.

Metric definitions (all denominators specified explicitly)
----------------------------------------------------------

false_alert_rate_per_lab_month
    Denominator : number of scored laboratory-month observations during
                  the stable period (month < change_point for shift scenario,
                  all months for stable scenario).
    Numerator   : number of those observations where alert == True.
    Interpretation : fraction of stable-period scored observations that
                  triggered a threshold crossing.
    Note : this is NOT the false-positive rate in a hypothesis-testing sense.
           It is an alert rate on observations known to have no true change.

detection_sensitivity
    Denominator : number of laboratories (n_labs) — the number of
                  independent change-detection opportunities.
    Numerator   : number of laboratories that produced at least one alert
                  within the detection window (months in [change_point,
                  change_point + detection_window - 1], inclusive).
    Interpretation : fraction of laboratories for which the detector
                  signalled at some point in the post-shift window.
    Note : "At least one alert in the window" is used as the detection
           criterion.  The detector has no memory; a single crossing does
           not constitute confirmation of a sustained change.

median_detection_delay_months
    Denominator : laboratories that produced at least one alert in any
                  post-shift month (month >= change_point), regardless
                  of window boundary.
    Numerator   : not applicable — this is a median of first-alert months.
    Definition  : median of (first_alert_month - change_point) across
                  detecting laboratories.
    Unit        : months.

missed_shift_rate
    Denominator : number of laboratories (n_labs).
    Numerator   : number of laboratories with zero alerts in any post-shift
                  month (month >= change_point) for the entire time series.
    Note        : "missed" means no detection at any point post-shift, not
                  just within a fixed window.

alerts_per_lab_month
    Denominator : number of scored laboratory-month observations.
    Numerator   : total alerts across all scored observations.

coverage_fraction
    Denominator : total rows (all laboratory-month observations).
    Numerator   : scored rows.

Scientific caveats
------------------
* The fixed threshold (0.30) is an experimental engineering parameter,
  not a clinically validated warning level.
* Some laboratories in the shift scenario have baseline resistance
  above or near the threshold (e.g., LAB_02 p_baseline=0.39); alerts
  from these labs may occur even pre-shift.  Metrics reflect this.
* With only one random seed per scenario, results are not generalisable.
  The multi-seed analysis (task 9) uses additional seeds to show
  variability, but these seeds were NOT used to choose the primary threshold.
* Do not tune the threshold using these evaluation scenarios.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DISP_SCORED = "scored"
DISP_SKIPPED = "skipped"
DISP_INVALID = "invalid"

# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------


@dataclass
class StableEvalResult:
    """
    Evaluation results for a stable (no-change) scenario.

    All metrics use laboratory-month observations as the unit.

    Attributes
    ----------
    scenario_label : str
        Human-readable label for this evaluation run.
    seed : int
        Generator seed used to produce the data.
    n_total_rows : int
        Total (lab, month) rows considered.
    n_scored_rows : int
        Rows where the detector produced a proportion (scored).
    n_skipped_rows : int
        Rows skipped due to NaN values.
    n_invalid_rows : int
        Rows with structurally invalid data (zero denom, etc.).
    coverage_fraction : float
        n_scored_rows / n_total_rows.
    n_alerts : int
        Number of scored observations that triggered an alert.
    false_alert_rate_per_lab_month : float
        n_alerts / n_scored_rows.
        Denominator: scored lab-month observations (no true change present).
        NOTE: not a false-positive rate in a hypothesis-testing sense.
    alerts_per_lab_month : float
        n_alerts / n_scored_rows  (same quantity, different name for clarity).
    skipped_reasons : Dict[str, int]
        Reason string → count of skipped/invalid rows.
    """

    scenario_label: str
    seed: int
    n_total_rows: int
    n_scored_rows: int
    n_skipped_rows: int
    n_invalid_rows: int
    coverage_fraction: float
    n_alerts: int
    false_alert_rate_per_lab_month: float
    alerts_per_lab_month: float
    detector_name: str = "fixed_threshold"
    skipped_reasons: Dict[str, int] = field(default_factory=dict)


@dataclass
class ShiftEvalResult:
    """
    Evaluation results for a sustained-shift scenario.

    Mixed units — see module docstring for definitions.

    Attributes
    ----------
    scenario_label : str
    seed : int
    change_point_month : int
        Ground-truth month at which the shift began (0-indexed).
    delta : float
        Ground-truth additive shift in resistance proportion.
    detection_window_months : int
        Number of months after change_point considered the "detection window".
    n_total_rows : int
    n_scored_rows : int
    n_skipped_rows : int
    n_invalid_rows : int
    coverage_fraction : float
    n_labs : int
        Number of distinct laboratories.

    --- Pre-shift metrics (lab-month unit) ---
    n_scored_pre_shift : int
        Scored observations with month < change_point.
    n_alerts_pre_shift : int
        Alerts in scored pre-shift observations.
    alert_rate_pre_shift : float
        n_alerts_pre_shift / n_scored_pre_shift.
        Denominator: pre-shift scored lab-month observations.

    --- Post-shift metrics (lab-month unit) ---
    n_scored_post_shift : int
    n_alerts_post_shift : int
    alert_rate_post_shift : float
        n_alerts_post_shift / n_scored_post_shift.

    --- Lab-level change-detection metrics ---
    n_labs_detecting_in_window : int
        Labs with ≥1 alert in [change_point, change_point + window - 1].
        Denominator for sensitivity: n_labs.
    detection_sensitivity : float
        n_labs_detecting_in_window / n_labs.
    n_labs_detecting_any_post_shift : int
        Labs with ≥1 alert at month >= change_point (entire remaining series).
    missed_shift_rate : float
        (n_labs - n_labs_detecting_any_post_shift) / n_labs.
        Denominator: n_labs.
    median_detection_delay_months : float or None
        Median of (first_alert_month - change_point) across labs that
        detected. None if no lab detected.
    first_alert_months_by_lab : Dict[str, Optional[int]]
        lab_id → first post-shift alert month (None if not detected).

    --- Alert burden ---
    alerts_per_lab_month : float
        Total alerts / n_scored_rows (all scored observations).
    skipped_reasons : Dict[str, int]
    """

    scenario_label: str
    seed: int
    change_point_month: int
    delta: float
    detection_window_months: int
    n_total_rows: int
    n_scored_rows: int
    n_skipped_rows: int
    n_invalid_rows: int
    coverage_fraction: float
    n_labs: int

    n_scored_pre_shift: int
    n_alerts_pre_shift: int
    alert_rate_pre_shift: float

    n_scored_post_shift: int
    n_alerts_post_shift: int
    alert_rate_post_shift: float

    n_labs_detecting_in_window: int
    detection_sensitivity: float
    n_labs_detecting_any_post_shift: int
    missed_shift_rate: float
    median_detection_delay_months: Optional[float]
    missed_in_window_rate: float = 0.0
    first_alert_months_by_lab: Dict[str, Optional[int]] = field(default_factory=dict)

    alerts_per_lab_month: float = 0.0
    detector_name: str = "fixed_threshold"
    skipped_reasons: Dict[str, int] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Multi-seed variability summary
# ---------------------------------------------------------------------------


@dataclass
class MultiSeedSummary:
    """
    Summary of a metric across multiple independent seeds.

    Attributes
    ----------
    metric_name : str
    seeds : List[int]
    values : List[float]
    mean : float
    std : float
    min : float
    max : float
    n_runs : int
    """

    metric_name: str
    seeds: List[int]
    values: List[float]
    mean: float
    std: float
    min: float
    max: float
    n_runs: int


# ---------------------------------------------------------------------------
# Core evaluator
# ---------------------------------------------------------------------------


class DetectorEvaluator:
    """
    Evaluates the fixed-threshold detector outputs against simulation ground truth.

    Ground truth is provided ONLY after detection is complete.
    This class never passes ground-truth data to the detector.

    Parameters
    ----------
    detection_window_months : int
        Number of months after change_point_month that count as the
        "detection window" for sensitivity calculation.  Default: 12.
    """

    def __init__(self, detection_window_months: int = 12) -> None:
        if detection_window_months < 1:
            raise ValueError(
                f"detection_window_months must be >= 1, got {detection_window_months}"
            )
        self.detection_window_months = detection_window_months

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate_stable(
        self,
        result_df: pd.DataFrame,
        metadata: dict,
        scenario_label: str = "stable",
        seed: int = -1,
        detector_name: str = "fixed_threshold",
    ) -> StableEvalResult:
        """
        Evaluate detector results on a stable (no-change) scenario.

        Parameters
        ----------
        result_df : pd.DataFrame
            Output of FixedThresholdDetector.detect().
        metadata : dict
            Simulation metadata (ground truth).  Used only to verify that
            the scenario is stable; not passed to the detector.
        scenario_label : str
            Human-readable label.
        seed : int
            Generator seed (for reporting).

        Returns
        -------
        StableEvalResult
        """
        self._check_result_columns(result_df)
        self._assert_scenario(metadata, expected="stable")

        n_total = len(result_df)
        scored = result_df[result_df["disposition"] == DISP_SCORED]
        skipped = result_df[result_df["disposition"] == DISP_SKIPPED]
        invalid = result_df[result_df["disposition"] == DISP_INVALID]

        n_scored = len(scored)
        n_skipped = len(skipped)
        n_invalid = len(invalid)
        n_alerts = int(scored["alert"].sum())

        coverage = n_scored / n_total if n_total > 0 else float("nan")
        false_alert_rate = n_alerts / n_scored if n_scored > 0 else float("nan")

        skipped_reasons = _count_reasons(
            pd.concat([skipped, invalid], ignore_index=True)
        )

        return StableEvalResult(
            scenario_label=scenario_label,
            seed=seed,
            n_total_rows=n_total,
            n_scored_rows=n_scored,
            n_skipped_rows=n_skipped,
            n_invalid_rows=n_invalid,
            coverage_fraction=coverage,
            n_alerts=n_alerts,
            false_alert_rate_per_lab_month=false_alert_rate,
            alerts_per_lab_month=false_alert_rate,  # same denominator
            detector_name=detector_name,
            skipped_reasons=skipped_reasons,
        )

    def evaluate_shift(
        self,
        result_df: pd.DataFrame,
        metadata: dict,
        scenario_label: str = "sustained_shift",
        seed: int = -1,
        detector_name: str = "fixed_threshold",
    ) -> ShiftEvalResult:
        """
        Evaluate detector results on a sustained-shift scenario.

        Parameters
        ----------
        result_df : pd.DataFrame
            Output of FixedThresholdDetector.detect().
        metadata : dict
            Simulation metadata produced by SyntheticAMRGenerator.generate().
            Used only for post-hoc evaluation; never passed to the detector.
        scenario_label : str
        seed : int

        Returns
        -------
        ShiftEvalResult
        """
        self._check_result_columns(result_df)
        self._assert_scenario(metadata, expected="sustained_shift")

        gt = metadata["ground_truth"]
        change_point = int(gt["change_point_month"])
        delta = float(gt["delta"])

        n_total = len(result_df)
        scored = result_df[result_df["disposition"] == DISP_SCORED]
        skipped = result_df[result_df["disposition"] == DISP_SKIPPED]
        invalid = result_df[result_df["disposition"] == DISP_INVALID]

        n_scored = len(scored)
        n_skipped = len(skipped)
        n_invalid = len(invalid)
        coverage = n_scored / n_total if n_total > 0 else float("nan")

        # --- Period splits ---
        pre_scored = scored[scored["month"] < change_point]
        post_scored = scored[scored["month"] >= change_point]

        n_scored_pre = len(pre_scored)
        n_alerts_pre = int(pre_scored["alert"].sum())
        alert_rate_pre = n_alerts_pre / n_scored_pre if n_scored_pre > 0 else float("nan")

        n_scored_post = len(post_scored)
        n_alerts_post = int(post_scored["alert"].sum())
        alert_rate_post = n_alerts_post / n_scored_post if n_scored_post > 0 else float("nan")

        # --- Lab-level detection ---
        labs = sorted(result_df["lab_id"].unique())
        n_labs = len(labs)

        window_end = change_point + self.detection_window_months  # exclusive
        first_alert_months: Dict[str, Optional[int]] = {}
        labs_in_window: int = 0
        labs_any_post: int = 0
        detection_delays: List[float] = []

        for lab in labs:
            lab_post = scored[
                (scored["lab_id"] == lab) & (scored["month"] >= change_point)
            ].sort_values("month")
            lab_alerts_post = lab_post[lab_post["alert"] == True]

            if len(lab_alerts_post) == 0:
                first_alert_months[lab] = None
            else:
                first_month = int(lab_alerts_post.iloc[0]["month"])
                first_alert_months[lab] = first_month
                labs_any_post += 1
                delay = first_month - change_point
                detection_delays.append(float(delay))

                if first_month < window_end:
                    labs_in_window += 1

        sensitivity = labs_in_window / n_labs if n_labs > 0 else float("nan")
        missed_in_window = (n_labs - labs_in_window) / n_labs if n_labs > 0 else float("nan")
        missed_rate = (n_labs - labs_any_post) / n_labs if n_labs > 0 else float("nan")
        median_delay = float(np.median(detection_delays)) if detection_delays else None
        total_alerts = int(scored["alert"].sum())
        alerts_per_lm = total_alerts / n_scored if n_scored > 0 else float("nan")

        skipped_reasons = _count_reasons(
            pd.concat([skipped, invalid], ignore_index=True)
        )

        return ShiftEvalResult(
            scenario_label=scenario_label,
            seed=seed,
            change_point_month=change_point,
            delta=delta,
            detection_window_months=self.detection_window_months,
            n_total_rows=n_total,
            n_scored_rows=n_scored,
            n_skipped_rows=n_skipped,
            n_invalid_rows=n_invalid,
            coverage_fraction=coverage,
            n_labs=n_labs,
            n_scored_pre_shift=n_scored_pre,
            n_alerts_pre_shift=n_alerts_pre,
            alert_rate_pre_shift=alert_rate_pre,
            n_scored_post_shift=n_scored_post,
            n_alerts_post_shift=n_alerts_post,
            alert_rate_post_shift=alert_rate_post,
            n_labs_detecting_in_window=labs_in_window,
            detection_sensitivity=sensitivity,
            n_labs_detecting_any_post_shift=labs_any_post,
            missed_shift_rate=missed_rate,
            median_detection_delay_months=median_delay,
            missed_in_window_rate=missed_in_window,
            first_alert_months_by_lab=first_alert_months,
            alerts_per_lab_month=alerts_per_lm,
            detector_name=detector_name,
            skipped_reasons=skipped_reasons,
        )

    # ------------------------------------------------------------------
    # Multi-seed variability
    # ------------------------------------------------------------------

    def summarise_variability(
        self,
        metric_name: str,
        seeds: List[int],
        values: List[float],
    ) -> MultiSeedSummary:
        """
        Summarise a scalar metric across multiple independent seeds.

        Parameters
        ----------
        metric_name : str
        seeds : List[int]
        values : List[float]

        Returns
        -------
        MultiSeedSummary
        """
        arr = np.array(values, dtype=float)
        return MultiSeedSummary(
            metric_name=metric_name,
            seeds=list(seeds),
            values=list(values),
            mean=float(np.mean(arr)),
            std=float(np.std(arr, ddof=1)) if len(arr) > 1 else float("nan"),
            min=float(np.min(arr)),
            max=float(np.max(arr)),
            n_runs=len(arr),
        )

    # ------------------------------------------------------------------
    # Result serialisation
    # ------------------------------------------------------------------

    def stable_result_to_row(self, r: StableEvalResult) -> dict:
        """Convert StableEvalResult to a flat dict for CSV export."""
        return {
            "detector": getattr(r, "detector_name", "fixed_threshold"),
            "scenario_type": "stable",
            "scenario_label": r.scenario_label,
            "seed": r.seed,
            "n_total_rows": r.n_total_rows,
            "n_scored_rows": r.n_scored_rows,
            "n_skipped_rows": r.n_skipped_rows,
            "n_invalid_rows": r.n_invalid_rows,
            "coverage_fraction": r.coverage_fraction,
            "coverage_pct": round(r.coverage_fraction * 100.0, 2) if not np.isnan(r.coverage_fraction) else None,
            "n_alerts": r.n_alerts,
            "false_alert_rate_per_lab_month": r.false_alert_rate_per_lab_month,
            "alerts_per_lab_month": r.alerts_per_lab_month,
            # Fields only relevant for shift scenario — left empty
            "change_point_month": None,
            "delta": None,
            "detection_window_months": None,
            "alert_rate_pre_shift": None,
            "alert_rate_post_shift": None,
            "detection_sensitivity": None,
            "missed_in_window_rate": None,
            "missed_shift_rate": None,
            "median_detection_delay_months": None,
            "n_labs_detecting_in_window": None,
            "n_labs_detecting_any_post_shift": None,
        }

    def shift_result_to_row(self, r: ShiftEvalResult) -> dict:
        """Convert ShiftEvalResult to a flat dict for CSV export."""
        return {
            "detector": getattr(r, "detector_name", "fixed_threshold"),
            "scenario_type": "sustained_shift",
            "scenario_label": r.scenario_label,
            "seed": r.seed,
            "n_total_rows": r.n_total_rows,
            "n_scored_rows": r.n_scored_rows,
            "n_skipped_rows": r.n_skipped_rows,
            "n_invalid_rows": r.n_invalid_rows,
            "coverage_fraction": r.coverage_fraction,
            "coverage_pct": round(r.coverage_fraction * 100.0, 2) if not np.isnan(r.coverage_fraction) else None,
            "n_alerts": r.n_alerts_pre_shift + r.n_alerts_post_shift,
            "false_alert_rate_per_lab_month": r.alert_rate_pre_shift,
            "alerts_per_lab_month": r.alerts_per_lab_month,
            "change_point_month": r.change_point_month,
            "delta": r.delta,
            "detection_window_months": r.detection_window_months,
            "alert_rate_pre_shift": r.alert_rate_pre_shift,
            "alert_rate_post_shift": r.alert_rate_post_shift,
            "detection_sensitivity": r.detection_sensitivity,
            "missed_in_window_rate": r.missed_in_window_rate,
            "missed_shift_rate": r.missed_shift_rate,
            "median_detection_delay_months": r.median_detection_delay_months,
            "n_labs_detecting_in_window": r.n_labs_detecting_in_window,
            "n_labs_detecting_any_post_shift": r.n_labs_detecting_any_post_shift,
        }

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _check_result_columns(df: pd.DataFrame) -> None:
        required = {"lab_id", "month", "alert", "disposition", "reason"}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(
                f"DetectorEvaluator: result_df is missing columns: {sorted(missing)}"
            )

    @staticmethod
    def _assert_scenario(metadata: dict, expected: str) -> None:
        actual = metadata.get("scenario", "")
        if actual != expected:
            raise ValueError(
                f"DetectorEvaluator: expected scenario='{expected}', "
                f"got '{actual}' from metadata."
            )


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------


def _count_reasons(df: pd.DataFrame) -> Dict[str, int]:
    """Tally skipped/invalid reason strings."""
    if df.empty or "reason" not in df.columns:
        return {}
    counts: Dict[str, int] = {}
    for r in df["reason"]:
        key = str(r).strip()
        counts[key] = counts.get(key, 0) + 1
    return counts


def results_to_dataframe(rows: List[dict]) -> pd.DataFrame:
    """
    Convert a list of result row dicts to a tidy DataFrame for CSV export.

    Parameters
    ----------
    rows : List[dict]
        Each dict is the output of stable_result_to_row or shift_result_to_row.

    Returns
    -------
    pd.DataFrame
    """
    return pd.DataFrame(rows)
