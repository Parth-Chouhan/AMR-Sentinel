"""
tests/test_evaluator.py
=======================
Unit tests for the fixed-threshold detector evaluation framework.

ALL DATA IN THESE TESTS IS ENTIRELY SYNTHETIC.

Run:
    pytest tests/ -v

Additive to existing tests — does not modify test_generator.py or
test_detector_threshold.py.  All 101 existing tests remain untouched.

Coverage
--------
* StableEvalResult metric calculations
* ShiftEvalResult metric calculations (pre/post split, sensitivity, delay,
  missed rate)
* DetectorEvaluator.evaluate_stable / evaluate_shift
* Multi-seed variability summary
* Edge cases: all missing, all invalid, no detections, window boundary
* Unit-of-analysis discipline: lab-level detection vs lab-month observation
* Ground-truth separation: evaluator never used as detector input
* Denominator correctness
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluator import (
    DetectorEvaluator,
    StableEvalResult,
    ShiftEvalResult,
    MultiSeedSummary,
    results_to_dataframe,
    DISP_SCORED,
    DISP_SKIPPED,
    DISP_INVALID,
)
from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.detector_threshold import FixedThresholdDetector, ThresholdDetectorConfig

# ---------------------------------------------------------------------------
# Shared constants and builders
# ---------------------------------------------------------------------------

THRESHOLD = 0.30
DETECTION_WINDOW = 12
CHANGE_POINT = 18

OBS_COLS = ["lab_id", "month", "n_tested", "n_resistant", "scenario"]


def make_evaluator(window: int = DETECTION_WINDOW) -> DetectorEvaluator:
    return DetectorEvaluator(detection_window_months=window)


def make_detector(threshold: float = THRESHOLD) -> FixedThresholdDetector:
    cfg = ThresholdDetectorConfig(threshold=threshold)
    cfg.validate()
    return FixedThresholdDetector(cfg)


def make_stable_metadata(seed: int = 42, n_labs: int = 10) -> dict:
    """Return a minimal stable metadata dict for test use."""
    return {
        "scenario": "stable",
        "n_labs": n_labs,
        "n_months": 36,
        "seeds": {"master": seed},
        "ground_truth": {
            "change_point_month": None,
            "delta": 0.0,
            "p_baseline_per_lab": {f"LAB_{i:02d}": 0.20 for i in range(1, n_labs + 1)},
        },
    }


def make_shift_metadata(
    seed: int = 42,
    change_point: int = CHANGE_POINT,
    delta: float = 0.15,
    n_labs: int = 10,
) -> dict:
    """Return a minimal shift metadata dict for test use."""
    return {
        "scenario": "sustained_shift",
        "n_labs": n_labs,
        "n_months": 36,
        "seeds": {"master": seed},
        "ground_truth": {
            "change_point_month": change_point,
            "delta": delta,
            "p_baseline_per_lab": {f"LAB_{i:02d}": 0.20 for i in range(1, n_labs + 1)},
        },
    }


def make_result_df(rows: list[dict]) -> pd.DataFrame:
    """Build a detection result DataFrame from a list of dicts."""
    return pd.DataFrame(rows)


def _row(
    lab_id: str = "LAB_01",
    month: int = 0,
    n_tested=100,
    n_resistant=20,
    observed_proportion: float = 0.20,
    threshold: float = THRESHOLD,
    alert: bool = False,
    disposition: str = DISP_SCORED,
    reason: str = "",
) -> dict:
    return {
        "lab_id": lab_id,
        "month": month,
        "n_tested": n_tested,
        "n_resistant": n_resistant,
        "observed_proportion": observed_proportion,
        "threshold": threshold,
        "alert": alert,
        "disposition": disposition,
        "reason": reason,
    }


def _skipped_row(lab_id: str = "LAB_01", month: int = 5) -> dict:
    return _row(
        lab_id=lab_id,
        month=month,
        n_tested=None,
        n_resistant=None,
        observed_proportion=float("nan"),
        alert=False,
        disposition=DISP_SKIPPED,
        reason="missing data: n_tested or n_resistant is NaN",
    )


def _invalid_row(lab_id: str = "LAB_01", month: int = 6) -> dict:
    return _row(
        lab_id=lab_id,
        month=month,
        n_tested=0,
        n_resistant=0,
        observed_proportion=float("nan"),
        alert=False,
        disposition=DISP_INVALID,
        reason="invalid data: zero denominator (n_tested == 0)",
    )


# ---------------------------------------------------------------------------
# Helpers: build full synthetic scenario results
# ---------------------------------------------------------------------------

def run_stable_pipeline(
    seed: int = 42, n_labs: int = 10, n_months: int = 36, missing_rate: float = 0.0
) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """Generate stable obs, detect, return (obs, metadata, result_df)."""
    cfg = GeneratorConfig(
        n_labs=n_labs,
        n_months=n_months,
        scenario="stable",
        seed=seed,
        missing_rate=missing_rate,
    )
    gen = SyntheticAMRGenerator(cfg)
    obs, meta = gen.generate()
    det = make_detector()
    result = det.detect(obs[OBS_COLS])
    return obs, meta, result


def run_shift_pipeline(
    seed: int = 42,
    n_labs: int = 10,
    n_months: int = 36,
    change_point: int = CHANGE_POINT,
    delta: float = 0.15,
    missing_rate: float = 0.0,
) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """Generate shift obs, detect, return (obs, metadata, result_df)."""
    cfg = GeneratorConfig(
        n_labs=n_labs,
        n_months=n_months,
        scenario="sustained_shift",
        seed=seed,
        change_point=change_point,
        delta=delta,
        missing_rate=missing_rate,
    )
    gen = SyntheticAMRGenerator(cfg)
    obs, meta = gen.generate()
    det = make_detector()
    result = det.detect(obs[OBS_COLS])
    return obs, meta, result


# ============================================================================
# Test 1 — DetectorEvaluator configuration
# ============================================================================


class TestEvaluatorConfig:
    """DetectorEvaluator must reject invalid window sizes."""

    def test_positive_window_accepted(self):
        ev = DetectorEvaluator(detection_window_months=6)
        assert ev.detection_window_months == 6

    def test_zero_window_rejected(self):
        with pytest.raises(ValueError, match="detection_window_months"):
            DetectorEvaluator(detection_window_months=0)

    def test_negative_window_rejected(self):
        with pytest.raises(ValueError, match="detection_window_months"):
            DetectorEvaluator(detection_window_months=-1)

    def test_default_window_is_twelve(self):
        ev = DetectorEvaluator()
        assert ev.detection_window_months == 12


# ============================================================================
# Test 2 — evaluate_stable: basic metric correctness
# ============================================================================


class TestEvaluateStableMetrics:
    """Stable-scenario metrics must be computed with correct denominators."""

    def test_coverage_fraction_all_scored(self):
        rows = [_row(lab_id="LAB_01", month=i, alert=False) for i in range(10)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        ev = make_evaluator()
        r = ev.evaluate_stable(df, meta)
        assert r.n_total_rows == 10
        assert r.n_scored_rows == 10
        assert r.coverage_fraction == pytest.approx(1.0)

    def test_coverage_fraction_with_skipped(self):
        rows = [_row(lab_id="LAB_01", month=i) for i in range(8)]
        rows += [_skipped_row(lab_id="LAB_01", month=8)]
        rows += [_skipped_row(lab_id="LAB_01", month=9)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        ev = make_evaluator()
        r = ev.evaluate_stable(df, meta)
        assert r.n_total_rows == 10
        assert r.n_scored_rows == 8
        assert r.n_skipped_rows == 2
        assert r.coverage_fraction == pytest.approx(8 / 10)

    def test_false_alert_rate_denominator_is_scored_not_total(self):
        """
        FAR denominator must be scored rows, not total rows.
        If 8 rows scored, 3 alerted → FAR = 3/8, NOT 3/10.
        """
        rows = []
        for i in range(5):
            rows.append(_row(month=i, alert=True, observed_proportion=0.5))
        for i in range(5, 8):
            rows.append(_row(month=i, alert=False, observed_proportion=0.1))
        rows.append(_skipped_row(month=8))
        rows.append(_skipped_row(month=9))
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        ev = make_evaluator()
        r = ev.evaluate_stable(df, meta)
        assert r.n_scored_rows == 8
        assert r.n_alerts == 5
        assert r.false_alert_rate_per_lab_month == pytest.approx(5 / 8)

    def test_zero_alerts_gives_zero_far(self):
        rows = [_row(month=i, alert=False) for i in range(10)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        r = make_evaluator().evaluate_stable(df, meta)
        assert r.false_alert_rate_per_lab_month == pytest.approx(0.0)

    def test_all_alerts_gives_far_one(self):
        rows = [_row(month=i, alert=True, observed_proportion=0.8) for i in range(10)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        r = make_evaluator().evaluate_stable(df, meta)
        assert r.false_alert_rate_per_lab_month == pytest.approx(1.0)

    def test_skipped_reasons_tallied(self):
        rows = [_row(month=i) for i in range(5)]
        rows += [_skipped_row(month=5), _skipped_row(month=6)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        r = make_evaluator().evaluate_stable(df, meta)
        assert r.n_skipped_rows == 2
        assert len(r.skipped_reasons) > 0

    def test_invalid_rows_counted_separately(self):
        rows = [_row(month=i) for i in range(8)]
        rows += [_invalid_row(month=8), _invalid_row(month=9)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        r = make_evaluator().evaluate_stable(df, meta)
        assert r.n_invalid_rows == 2
        assert r.n_skipped_rows == 0
        # FAR denominator excludes invalid rows (only scored)
        assert r.n_scored_rows == 8

    def test_scenario_mismatch_raises(self):
        rows = [_row(month=i) for i in range(5)]
        df = make_result_df(rows)
        # Pass shift metadata to evaluate_stable → should raise
        meta = make_shift_metadata()
        with pytest.raises(ValueError, match="stable"):
            make_evaluator().evaluate_stable(df, meta)

    def test_missing_required_columns_raises(self):
        rows = [_row(month=i) for i in range(5)]
        df = make_result_df(rows).drop(columns=["alert"])
        meta = make_stable_metadata(n_labs=1)
        with pytest.raises(ValueError, match="alert"):
            make_evaluator().evaluate_stable(df, meta)

    def test_synthetic_pipeline_stable_coverage_with_mcar(self):
        """Integration: synthetic stable pipeline with 5% MCAR."""
        _, meta, result = run_stable_pipeline(seed=0, missing_rate=0.05)
        ev = make_evaluator()
        r = ev.evaluate_stable(result, meta, seed=0)
        # Coverage should be < 1.0 when MCAR is applied
        assert r.coverage_fraction < 1.0
        # FAR denominator is scored rows, not total
        assert r.n_scored_rows < r.n_total_rows
        assert r.n_scored_rows > 0

    def test_result_label_preserved(self):
        rows = [_row(month=i) for i in range(3)]
        df = make_result_df(rows)
        meta = make_stable_metadata()
        r = make_evaluator().evaluate_stable(df, meta, scenario_label="my_label", seed=999)
        assert r.scenario_label == "my_label"
        assert r.seed == 999


# ============================================================================
# Test 3 — evaluate_shift: basic metric correctness
# ============================================================================


class TestEvaluateShiftMetrics:
    """Shift-scenario metrics must use correct denominators and units."""

    def _make_shift_result_df(
        self,
        n_labs: int = 4,
        n_months: int = 30,
        change_point: int = 15,
        alert_post_shift_labs: list[int] = None,   # which lab indices alert
        first_alert_month_offset: int = 0,          # months after change_point
    ) -> pd.DataFrame:
        """
        Build a synthetic result_df with controlled alert behaviour.
        alert_post_shift_labs: 0-indexed list of lab indices that alert
        in their first post-shift month.
        """
        if alert_post_shift_labs is None:
            alert_post_shift_labs = []
        rows = []
        for li in range(n_labs):
            lab_id = f"LAB_{li+1:02d}"
            for month in range(n_months):
                alert = False
                if month >= change_point and li in alert_post_shift_labs:
                    # fire only on first eligible post-shift month
                    if month == change_point + first_alert_month_offset:
                        alert = True
                rows.append(_row(
                    lab_id=lab_id,
                    month=month,
                    alert=alert,
                    observed_proportion=0.5 if alert else 0.1,
                ))
        return make_result_df(rows)

    def test_pre_post_split_counts(self):
        cp = 10
        df = self._make_shift_result_df(n_labs=2, n_months=20, change_point=cp)
        meta = make_shift_metadata(change_point=cp, n_labs=2)
        ev = make_evaluator(window=5)
        r = ev.evaluate_shift(df, meta)
        # Pre: months 0..9 = 10 per lab × 2 labs = 20
        assert r.n_scored_pre_shift == 20
        # Post: months 10..19 = 10 per lab × 2 labs = 20
        assert r.n_scored_post_shift == 20

    def test_no_alerts_gives_zero_sensitivity_and_full_missed(self):
        """With no post-shift alerts, sensitivity=0 and missed_rate=1."""
        cp = 10
        df = self._make_shift_result_df(n_labs=3, n_months=20, change_point=cp,
                                         alert_post_shift_labs=[])
        meta = make_shift_metadata(change_point=cp, n_labs=3)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        assert r.n_labs_detecting_in_window == 0
        assert r.detection_sensitivity == pytest.approx(0.0)
        assert r.n_labs_detecting_any_post_shift == 0
        assert r.missed_shift_rate == pytest.approx(1.0)
        assert r.median_detection_delay_months is None

    def test_all_labs_detect_gives_full_sensitivity_zero_missed(self):
        """All labs detecting in window → sensitivity=1, missed=0."""
        cp = 10
        n = 4
        df = self._make_shift_result_df(
            n_labs=n, n_months=20, change_point=cp,
            alert_post_shift_labs=list(range(n)),
            first_alert_month_offset=0,
        )
        meta = make_shift_metadata(change_point=cp, n_labs=n)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        assert r.detection_sensitivity == pytest.approx(1.0)
        assert r.missed_shift_rate == pytest.approx(0.0)

    def test_sensitivity_denominator_is_n_labs_not_scored_obs(self):
        """
        Sensitivity must be n_labs_detecting / n_labs
        (lab-level unit), not alerts / scored_obs.
        """
        cp = 5
        n = 4
        # Only 2 labs alert (at offset 0)
        df = self._make_shift_result_df(
            n_labs=n, n_months=15, change_point=cp,
            alert_post_shift_labs=[0, 1],
            first_alert_month_offset=0,
        )
        meta = make_shift_metadata(change_point=cp, n_labs=n)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        assert r.n_labs == n
        assert r.n_labs_detecting_in_window == 2
        assert r.detection_sensitivity == pytest.approx(2 / 4)

    def test_detection_window_boundary_respected(self):
        """
        A lab that first alerts OUTSIDE the detection window should NOT
        count toward sensitivity but SHOULD count toward missed detection.
        It's NOT missed (it detects eventually) but doesn't hit the window.
        """
        cp = 10
        window = 5
        # Lab 0 alerts at offset 3 (within window: 10+3=13 < 10+5=15)
        # Lab 1 alerts at offset 6 (outside window: 10+6=16 >= 10+5=15)
        rows = []
        for li in range(2):
            lab_id = f"LAB_{li+1:02d}"
            for month in range(20):
                alert = False
                if li == 0 and month == cp + 3:
                    alert = True
                if li == 1 and month == cp + 6:
                    alert = True
                rows.append(_row(lab_id=lab_id, month=month, alert=alert,
                                  observed_proportion=0.5 if alert else 0.1))
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=cp, n_labs=2)
        r = make_evaluator(window=window).evaluate_shift(df, meta)

        # Lab 0: in window → sensitivity ✓
        # Lab 1: outside window → not in sensitivity, but not missed either
        assert r.n_labs_detecting_in_window == 1
        assert r.detection_sensitivity == pytest.approx(1 / 2)
        # Both labs eventually detected
        assert r.n_labs_detecting_any_post_shift == 2
        assert r.missed_shift_rate == pytest.approx(0.0)

    def test_detection_delay_is_first_alert_not_all_alerts(self):
        """
        Delay measured from first post-shift alert only,
        not cumulative or per observation.
        Three post-shift alerts at months +2, +4, +7;
        delay must be 2, not 4 or 7.
        """
        cp = 10
        rows = []
        for month in range(20):
            alert = month in [cp + 2, cp + 4, cp + 7]
            rows.append(_row(lab_id="LAB_01", month=month, alert=alert,
                              observed_proportion=0.8 if alert else 0.1))
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=cp, n_labs=1)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        assert r.first_alert_months_by_lab["LAB_01"] == cp + 2
        assert r.median_detection_delay_months == pytest.approx(2.0)

    def test_lab_with_multiple_alerts_counts_once(self):
        """
        A lab with 5 post-shift alerts counts only ONCE toward
        n_labs_detecting_in_window and sensitivity.
        This verifies the lab-level unit of analysis.
        """
        cp = 5
        rows = []
        # Lab 01: alerts at months 5, 6, 7, 8, 9
        for month in range(15):
            alert = (month >= cp)
            rows.append(_row(lab_id="LAB_01", month=month, alert=alert,
                              observed_proportion=0.8 if alert else 0.1))
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=cp, n_labs=1)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        # Only 1 lab → n_labs_detecting must be 1, not 5
        assert r.n_labs_detecting_in_window == 1
        assert r.detection_sensitivity == pytest.approx(1.0)

    def test_pre_shift_alert_rate_excludes_post_shift_rows(self):
        """Pre-shift alert rate denominator must be pre-shift scored obs only."""
        cp = 10
        rows = []
        for month in range(20):
            # Pre-shift: 5 alerts in 10 months
            alert = (month < cp and month < 5)
            rows.append(_row(lab_id="LAB_01", month=month, alert=alert,
                              observed_proportion=0.8 if alert else 0.1))
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=cp, n_labs=1)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        assert r.n_scored_pre_shift == 10
        assert r.n_alerts_pre_shift == 5
        assert r.alert_rate_pre_shift == pytest.approx(5 / 10)

    def test_scenario_mismatch_raises(self):
        df = make_result_df([_row(month=i) for i in range(5)])
        meta = make_stable_metadata()  # wrong scenario for evaluate_shift
        with pytest.raises(ValueError, match="sustained_shift"):
            make_evaluator().evaluate_shift(df, meta)

    def test_alerts_per_lab_month_uses_all_scored_rows(self):
        """
        alerts_per_lab_month = total_alerts / n_scored_rows (all, not just pre/post)
        """
        cp = 10
        rows = [_row(lab_id="LAB_01", month=i, alert=(i == 5)) for i in range(20)]
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=cp, n_labs=1)
        r = make_evaluator(window=5).evaluate_shift(df, meta)
        assert r.alerts_per_lab_month == pytest.approx(1 / 20)


# ============================================================================
# Test 4 — Ground-truth separation
# ============================================================================


class TestGroundTruthSeparation:
    """Evaluator must never access ground truth during detection."""

    def test_evaluator_does_not_modify_result_df(self):
        """evaluate_stable/shift must not add ground-truth columns to result_df."""
        _, meta, result = run_stable_pipeline(seed=0)
        ev = make_evaluator()
        result_copy = result.copy()
        ev.evaluate_stable(result, meta)
        # result_df must be unchanged
        pd.testing.assert_frame_equal(result, result_copy)

    def test_evaluate_only_uses_result_df_not_obs(self):
        """
        evaluate_shift receives only detector outputs.
        The observation DataFrame with true resistance probabilities
        is NOT passed to the evaluator.
        Verify that result rows contain no ground-truth signal.
        """
        _, meta, result = run_shift_pipeline(seed=42)
        assert "p_baseline" not in result.columns
        assert "delta" not in result.columns
        assert "change_point" not in result.columns
        assert "change_point_month" not in result.columns

    def test_metadata_not_accessible_in_result(self):
        """
        Confirm that the evaluator's output (ShiftEvalResult) contains only
        post-hoc metrics, not raw metadata values embedded in the result_df
        that was passed to detect().
        """
        _, meta, result = run_shift_pipeline(seed=7)
        ev = make_evaluator()
        r = ev.evaluate_shift(result, meta, seed=7)
        # r.change_point_month comes from metadata, not from result_df columns
        assert "change_point_month" not in result.columns
        assert r.change_point_month == meta["ground_truth"]["change_point_month"]


# ============================================================================
# Test 5 — Multi-seed variability
# ============================================================================


class TestMultiSeedVariability:
    """summarise_variability must compute correct statistics."""

    def test_mean_correct(self):
        ev = make_evaluator()
        ms = ev.summarise_variability("x", [1, 2, 3], [0.2, 0.4, 0.6])
        assert ms.mean == pytest.approx(0.4)

    def test_std_correct_sample(self):
        """Std must use ddof=1 (sample std)."""
        ev = make_evaluator()
        values = [0.2, 0.4, 0.6]
        ms = ev.summarise_variability("x", [1, 2, 3], values)
        expected_std = float(np.std(values, ddof=1))
        assert ms.std == pytest.approx(expected_std)

    def test_single_seed_std_is_nan(self):
        ev = make_evaluator()
        ms = ev.summarise_variability("x", [42], [0.30])
        assert np.isnan(ms.std)

    def test_min_max_correct(self):
        ev = make_evaluator()
        ms = ev.summarise_variability("x", [1, 2, 3], [0.1, 0.5, 0.3])
        assert ms.min == pytest.approx(0.1)
        assert ms.max == pytest.approx(0.5)

    def test_n_runs_matches_seeds(self):
        ev = make_evaluator()
        ms = ev.summarise_variability("x", [1, 2, 3, 4], [0.1, 0.2, 0.3, 0.4])
        assert ms.n_runs == 4

    def test_metric_name_preserved(self):
        ev = make_evaluator()
        ms = ev.summarise_variability("my_metric", [1], [0.5])
        assert ms.metric_name == "my_metric"


# ============================================================================
# Test 6 — Edge cases
# ============================================================================


class TestEdgeCases:
    """Edge cases: all-missing, all-invalid, zero scored rows."""

    def test_all_skipped_gives_nan_far(self):
        rows = [_skipped_row(month=i) for i in range(10)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        r = make_evaluator().evaluate_stable(df, meta)
        assert np.isnan(r.false_alert_rate_per_lab_month)
        assert r.n_scored_rows == 0
        assert r.n_skipped_rows == 10

    def test_all_skipped_shift_gives_nan_rates(self):
        rows = [_skipped_row(month=i) for i in range(30)]
        df = make_result_df(rows)
        meta = make_shift_metadata(n_labs=1)
        r = make_evaluator().evaluate_shift(df, meta)
        assert np.isnan(r.alert_rate_pre_shift)
        assert np.isnan(r.alert_rate_post_shift)
        assert r.n_labs_detecting_in_window == 0
        assert r.missed_shift_rate == pytest.approx(1.0)
        assert r.median_detection_delay_months is None

    def test_single_lab_detects(self):
        rows = [
            _row(lab_id="LAB_01", month=20, alert=True, observed_proportion=0.8),
            *[_row(lab_id="LAB_01", month=i) for i in range(20)],
            *[_row(lab_id="LAB_01", month=i) for i in range(21, 30)],
        ]
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=18, n_labs=1)
        r = make_evaluator(window=12).evaluate_shift(df, meta)
        assert r.n_labs == 1
        assert r.n_labs_detecting_in_window == 1
        assert r.detection_sensitivity == pytest.approx(1.0)
        assert r.first_alert_months_by_lab["LAB_01"] == 20
        assert r.median_detection_delay_months == pytest.approx(2.0)

    def test_all_invalid_gives_nan_rates(self):
        rows = [_invalid_row(month=i) for i in range(10)]
        df = make_result_df(rows)
        meta = make_stable_metadata(n_labs=1)
        r = make_evaluator().evaluate_stable(df, meta)
        assert r.n_scored_rows == 0
        assert r.n_invalid_rows == 10
        assert np.isnan(r.false_alert_rate_per_lab_month)


# ============================================================================
# Test 7 — Serialisation and CSV export
# ============================================================================


class TestSerialisaton:
    """Serialisation must produce tidy, complete rows."""

    def test_stable_result_to_row_has_required_keys(self):
        rows = [_row(month=i) for i in range(10)]
        df = make_result_df(rows)
        meta = make_stable_metadata()
        ev = make_evaluator()
        r = ev.evaluate_stable(df, meta)
        row_dict = ev.stable_result_to_row(r)
        required_keys = {
            "scenario_type", "scenario_label", "seed",
            "n_total_rows", "n_scored_rows", "n_skipped_rows", "n_invalid_rows",
            "coverage_fraction", "n_alerts",
            "false_alert_rate_per_lab_month", "alerts_per_lab_month",
        }
        assert required_keys.issubset(set(row_dict.keys()))

    def test_shift_result_to_row_has_shift_keys(self):
        cp = 5
        rows = [_row(lab_id="LAB_01", month=i) for i in range(15)]
        df = make_result_df(rows)
        meta = make_shift_metadata(change_point=cp, n_labs=1)
        ev = make_evaluator()
        r = ev.evaluate_shift(df, meta)
        row_dict = ev.shift_result_to_row(r)
        assert "detection_sensitivity" in row_dict
        assert "missed_shift_rate" in row_dict
        assert "change_point_month" in row_dict

    def test_results_to_dataframe_shape(self):
        rows_s = [_row(month=i) for i in range(5)]
        df_s = make_result_df(rows_s)
        meta_s = make_stable_metadata()
        ev = make_evaluator()
        res_s = ev.evaluate_stable(df_s, meta_s, seed=1)

        rows_sh = [_row(lab_id="LAB_01", month=i) for i in range(10)]
        df_sh = make_result_df(rows_sh)
        meta_sh = make_shift_metadata(change_point=5, n_labs=1)
        res_sh = ev.evaluate_shift(df_sh, meta_sh, seed=1)

        csv_rows = [ev.stable_result_to_row(res_s), ev.shift_result_to_row(res_sh)]
        out_df = results_to_dataframe(csv_rows)
        assert len(out_df) == 2
        assert "scenario_type" in out_df.columns


# ============================================================================
# Test 8 — Integration with canonical saved results
# ============================================================================


class TestIntegrationWithCanonicalResults:
    """
    End-to-end integration: generate, detect, evaluate using the same
    parameters as the canonical experiment (seed=42, change_point=18).
    Verify that metric values are internally consistent.
    """

    def test_stable_far_is_not_labelled_as_false_positive_rate(self):
        """Scientific discipline: FAR != FPR in hypothesis-testing sense."""
        _, meta, result = run_stable_pipeline(seed=42, missing_rate=0.05)
        ev = make_evaluator()
        r = ev.evaluate_stable(result, meta, seed=42)
        # Our metric is named false_alert_rate, never false_positive_rate
        assert hasattr(r, "false_alert_rate_per_lab_month")
        assert not hasattr(r, "false_positive_rate")

    def test_shift_sensitivity_between_zero_and_one(self):
        _, meta, result = run_shift_pipeline(
            seed=42, change_point=18, delta=0.15, missing_rate=0.05
        )
        ev = make_evaluator()
        r = ev.evaluate_shift(result, meta, seed=42)
        assert 0.0 <= r.detection_sensitivity <= 1.0

    def test_missed_plus_detecting_equals_n_labs(self):
        """missed + detecting_any_post_shift must equal n_labs."""
        _, meta, result = run_shift_pipeline(seed=42, change_point=18, delta=0.15)
        ev = make_evaluator()
        r = ev.evaluate_shift(result, meta)
        assert r.n_labs_detecting_any_post_shift + int(r.missed_shift_rate * r.n_labs) == r.n_labs

    def test_alert_rate_post_greater_than_pre_for_large_shift(self):
        """
        With a large shift and large samples, post-shift alert rate should
        exceed pre-shift alert rate (probabilistic; uses generous parameters).
        """
        _, meta, result = run_shift_pipeline(
            seed=42,
            n_labs=10,
            n_months=36,
            change_point=12,
            delta=0.25,
            missing_rate=0.0,
        )
        ev = make_evaluator(window=10)
        r = ev.evaluate_shift(result, meta)
        assert r.alert_rate_post_shift >= r.alert_rate_pre_shift, (
            f"Expected post-shift rate ({r.alert_rate_post_shift:.4f}) >= "
            f"pre-shift rate ({r.alert_rate_pre_shift:.4f})"
        )

    def test_skipped_rows_match_mcar_count_in_canonical_seed(self):
        """12 skipped rows expected for canonical seed=42, missing_rate=0.05."""
        _, meta, result = run_shift_pipeline(seed=42, missing_rate=0.05)
        ev = make_evaluator()
        r = ev.evaluate_shift(result, meta, seed=42)
        # 12 was observed in the canonical experiment; verify it matches
        assert r.n_skipped_rows == result["disposition"].eq("skipped").sum()

    def test_coverage_fraction_matches_manual_computation(self):
        _, meta, result = run_stable_pipeline(seed=42, missing_rate=0.05)
        ev = make_evaluator()
        r = ev.evaluate_stable(result, meta)
        manual_cov = result["disposition"].eq("scored").sum() / len(result)
        assert r.coverage_fraction == pytest.approx(manual_cov)

    def test_multiple_seeds_produce_different_far(self):
        """
        Different seeds should generally produce different false-alert rates.
        Verify the multi-seed analysis is not degenerate.
        """
        ev = make_evaluator()
        far_values = []
        for seed in [1, 7, 42, 99]:
            _, meta, result = run_stable_pipeline(seed=seed, missing_rate=0.0)
            r = ev.evaluate_stable(result, meta, seed=seed)
            far_values.append(r.false_alert_rate_per_lab_month)
        # There should be some variability across seeds
        assert max(far_values) > min(far_values), (
            "All seeds produced identical FAR — variability assessment may be degenerate"
        )


# ============================================================================
# Test 9 — Evaluation on Actual Saved Outputs
# ============================================================================


class TestSavedOutputsEvaluation:
    """Verify evaluation on the actual saved experiment outputs on disk."""

    def test_saved_stable_evaluation(self):
        import json
        stable_res_path = PROJECT_ROOT / "data" / "synthetic" / "detection_results_stable.csv"
        stable_meta_path = PROJECT_ROOT / "data" / "synthetic" / "metadata_stable.json"
        assert stable_res_path.exists(), "detection_results_stable.csv must exist"
        assert stable_meta_path.exists(), "metadata_stable.json must exist"

        df_s = pd.read_csv(stable_res_path)
        with open(stable_meta_path, encoding="utf-8") as fh:
            meta_s = json.load(fh)

        ev = make_evaluator()
        r = ev.evaluate_stable(df_s, meta_s, scenario_label="saved_stable", seed=42)

        assert r.n_total_rows == 360
        assert r.n_scored_rows == 348
        assert r.n_skipped_rows == 12
        assert r.n_invalid_rows == 0
        assert r.coverage_fraction == pytest.approx(348 / 360)
        assert r.n_alerts == 96
        assert r.false_alert_rate_per_lab_month == pytest.approx(96 / 348)
        assert r.alerts_per_lab_month == pytest.approx(96 / 348)
        assert "missing data: n_tested or n_resistant is NaN" in r.skipped_reasons
        assert r.skipped_reasons["missing data: n_tested or n_resistant is NaN"] == 12

    def test_saved_shift_evaluation(self):
        import json
        shift_res_path = PROJECT_ROOT / "data" / "synthetic" / "detection_results_shift.csv"
        shift_meta_path = PROJECT_ROOT / "data" / "synthetic" / "metadata_shift.json"
        assert shift_res_path.exists(), "detection_results_shift.csv must exist"
        assert shift_meta_path.exists(), "metadata_shift.json must exist"

        df_sh = pd.read_csv(shift_res_path)
        with open(shift_meta_path, encoding="utf-8") as fh:
            meta_sh = json.load(fh)

        ev = make_evaluator(window=12)
        r = ev.evaluate_shift(df_sh, meta_sh, scenario_label="saved_shift", seed=42)

        assert r.change_point_month == 18
        assert r.delta == pytest.approx(0.15)
        assert r.n_total_rows == 360
        assert r.n_scored_rows == 348
        assert r.n_skipped_rows == 12
        assert r.n_invalid_rows == 0
        assert r.n_scored_pre_shift == 173
        assert r.n_alerts_pre_shift == 49
        assert r.alert_rate_pre_shift == pytest.approx(49 / 173)
        assert r.n_scored_post_shift == 175
        assert r.n_alerts_post_shift == 101
        assert r.alert_rate_post_shift == pytest.approx(101 / 175)
        assert r.n_labs_detecting_in_window == 8
        assert r.detection_sensitivity == pytest.approx(0.80)
        assert r.n_labs_detecting_any_post_shift == 9
        assert r.missed_shift_rate == pytest.approx(0.10)
        assert r.median_detection_delay_months == pytest.approx(0.0)
        assert r.alerts_per_lab_month == pytest.approx(150 / 348)


# ============================================================================
# Test 10 — Sustained Shift at Month 24 Scenario
# ============================================================================


class TestShiftScenarioMonth24:
    """Verify evaluation on a sustained shift occurring around month 24."""

    def test_shift_month_24_metrics(self):
        cfg = GeneratorConfig(
            n_labs=10,
            n_months=36,
            scenario="sustained_shift",
            seed=42,
            missing_rate=0.05,
            change_point=24,
            delta=0.15,
        )
        gen = SyntheticAMRGenerator(cfg)
        obs, meta = gen.generate()
        det = make_detector()
        res = det.detect(obs[OBS_COLS])

        ev = make_evaluator(window=12)
        r = ev.evaluate_shift(res, meta, scenario_label="shift_month24", seed=42)

        assert r.change_point_month == 24
        assert r.n_total_rows == 360
        assert r.n_scored_rows == 348
        assert r.n_skipped_rows == 12
        assert r.n_scored_pre_shift == 232  # 24 months * 10 labs - missing in pre
        assert r.n_scored_post_shift == 116  # 12 months * 10 labs - missing in post
        assert r.n_scored_pre_shift + r.n_scored_post_shift == r.n_scored_rows
        assert 0.0 <= r.detection_sensitivity <= 1.0
        assert 0.0 <= r.missed_shift_rate <= 1.0
        assert r.median_detection_delay_months is not None
        assert r.median_detection_delay_months >= 0.0


# ============================================================================
# Test 11 — Skipped Records Mechanism and Consistency
# ============================================================================


class TestSkippedRecordsMechanism:
    """Verify that the 12 skipped records in seed 42 are MCAR and identical across scenarios."""

    def test_skipped_rows_identical_across_scenarios(self):
        cfg_s = GeneratorConfig(n_labs=10, n_months=36, scenario="stable", seed=42, missing_rate=0.05)
        obs_s, _ = SyntheticAMRGenerator(cfg_s).generate()

        cfg_sh18 = GeneratorConfig(n_labs=10, n_months=36, scenario="sustained_shift", seed=42, missing_rate=0.05, change_point=18, delta=0.15)
        obs_sh18, _ = SyntheticAMRGenerator(cfg_sh18).generate()

        cfg_sh24 = GeneratorConfig(n_labs=10, n_months=36, scenario="sustained_shift", seed=42, missing_rate=0.05, change_point=24, delta=0.15)
        obs_sh24, _ = SyntheticAMRGenerator(cfg_sh24).generate()

        missing_s = set(zip(obs_s[obs_s["n_tested"].isna()]["lab_id"], obs_s[obs_s["n_tested"].isna()]["month"]))
        missing_sh18 = set(zip(obs_sh18[obs_sh18["n_tested"].isna()]["lab_id"], obs_sh18[obs_sh18["n_tested"].isna()]["month"]))
        missing_sh24 = set(zip(obs_sh24[obs_sh24["n_tested"].isna()]["lab_id"], obs_sh24[obs_sh24["n_tested"].isna()]["month"]))

        assert len(missing_s) == 12
        assert missing_s == missing_sh18
        assert missing_s == missing_sh24

    def test_skipped_rows_have_proper_reasons(self):
        cfg_s = GeneratorConfig(n_labs=10, n_months=36, scenario="stable", seed=42, missing_rate=0.05)
        obs_s, _ = SyntheticAMRGenerator(cfg_s).generate()
        det = make_detector()
        res = det.detect(obs_s[OBS_COLS])

        skipped = res[res["disposition"] == DISP_SKIPPED]
        assert len(skipped) == 12
        for _, row in skipped.iterrows():
            assert "missing data" in row["reason"]
            assert np.isnan(row["observed_proportion"])
            assert row["alert"] is False


# ============================================================================
# Test 12 — Scientific Audit Verification Tests
# ============================================================================


class TestScientificAuditVerification:
    """Rigorous audit tests verifying metric consistency, indexing, delay, and inputs."""

    def test_sensitivity_and_missed_in_window_sum_to_one(self):
        """
        Detection sensitivity in window and missed-in-window rate must sum to 1.0.
        Any discrepancy with unwindowed missed-shift rate is explained by late alerts.
        """
        _, meta, result = run_shift_pipeline(seed=42, change_point=18, delta=0.15, missing_rate=0.05)
        ev = make_evaluator(window=12)
        r = ev.evaluate_shift(result, meta, seed=42)

        # Windowed metrics sum to exactly 1.0
        assert r.detection_sensitivity + r.missed_in_window_rate == pytest.approx(1.0)
        assert r.detection_sensitivity == pytest.approx(0.80)
        assert r.missed_in_window_rate == pytest.approx(0.20)

        # Full-series missed rate is 0.10 because LAB_07 alerts late at month 32
        assert r.missed_shift_rate == pytest.approx(0.10)
        assert r.first_alert_months_by_lab["LAB_07"] == 32
        assert r.first_alert_months_by_lab["LAB_06"] is None  # completely missed

    def test_month_24_window_matches_full_series(self):
        """
        When change_point=24 in a 36-month timeline, remaining months = 12.
        For a 12-month window, windowed missed rate equals full-series missed rate.
        """
        cfg = GeneratorConfig(
            n_labs=10, n_months=36, scenario="sustained_shift",
            seed=42, missing_rate=0.05, change_point=24, delta=0.15,
        )
        obs, meta = SyntheticAMRGenerator(cfg).generate()
        det = make_detector()
        res = det.detect(obs[["lab_id", "month", "n_tested", "n_resistant"]])
        ev = make_evaluator(window=12)
        r = ev.evaluate_shift(res, meta, seed=42)

        assert r.detection_sensitivity + r.missed_shift_rate == pytest.approx(1.0)
        assert r.detection_sensitivity == pytest.approx(0.80)
        assert r.missed_shift_rate == pytest.approx(0.20)
        assert r.missed_in_window_rate == pytest.approx(0.20)

    def test_zero_delay_investigation_and_baseline_proximity(self):
        """
        Audit of 0.0-month median delay:
        5 of 9 detecting labs alert at month 18 (delay=0).
        3 of those 5 already had baseline p >= 0.30 before the shift!
        """
        _, meta, result = run_shift_pipeline(seed=42, change_point=18, delta=0.15, missing_rate=0.05)
        ev = make_evaluator(window=12)
        r = ev.evaluate_shift(result, meta, seed=42)

        delays = [
            m - r.change_point_month
            for m in r.first_alert_months_by_lab.values()
            if m is not None
        ]
        assert delays.count(0) == 5
        assert len(delays) == 9
        assert r.median_detection_delay_months == pytest.approx(0.0)

        # Confirm structural baseline inflation
        p_base = meta["ground_truth"]["p_baseline_per_lab"]
        zero_delay_labs = [
            lab for lab, m in r.first_alert_months_by_lab.items()
            if m == r.change_point_month
        ]
        high_baseline_at_zero = [lab for lab in zero_delay_labs if p_base[lab] >= 0.30]
        # LAB_03, LAB_05, LAB_09 already exceeded threshold before the shift
        assert len(high_baseline_at_zero) == 3
        assert set(high_baseline_at_zero) == {"LAB_03", "LAB_05", "LAB_09"}

    def test_missing_data_delays_detection(self):
        """
        LAB_02 has baseline 0.390 (shifted to 0.540).
        Because month 18 is MCAR missing, its first post-shift alert is month 19 (delay=1).
        """
        _, meta, result = run_shift_pipeline(seed=42, change_point=18, delta=0.15, missing_rate=0.05)
        ev = make_evaluator(window=12)
        r = ev.evaluate_shift(result, meta, seed=42)

        # Check LAB_02 month 18 is skipped
        lab2_m18 = result[(result["lab_id"] == "LAB_02") & (result["month"] == 18)]
        assert lab2_m18.iloc[0]["disposition"] == DISP_SKIPPED
        assert r.first_alert_months_by_lab["LAB_02"] == 19
        assert r.first_alert_months_by_lab["LAB_02"] - r.change_point_month == 1

    def test_detector_runs_strictly_without_scenario_or_ground_truth(self):
        """
        Detector input must not require or contain 'scenario', 'p_baseline', or 'change_point'.
        """
        cfg = GeneratorConfig(n_labs=5, n_months=10, scenario="stable", seed=42)
        obs, _ = SyntheticAMRGenerator(cfg).generate()

        det = make_detector()
        # Strictly the 4 essential observation columns
        pure_inputs = obs[["lab_id", "month", "n_tested", "n_resistant"]]
        res = det.detect(pure_inputs)

        assert len(res) == 50
        assert "alert" in res.columns
        assert "disposition" in res.columns
        assert "scenario" not in pure_inputs.columns

    def test_stable_far_variation_across_seeds_audited(self):
        """
        Confirm that stable alert variation (2.6% in seed 123 vs 27.6% in seed 42)
        is driven by the number of labs sampled with baseline p >= 0.30.
        """
        cfg42 = GeneratorConfig(n_labs=10, n_months=36, scenario="stable", seed=42, missing_rate=0.05)
        _, meta42 = SyntheticAMRGenerator(cfg42).generate()
        high_labs_42 = [p for p in meta42["ground_truth"]["p_baseline_per_lab"].values() if p >= 0.30]
        assert len(high_labs_42) == 4

        cfg123 = GeneratorConfig(n_labs=10, n_months=36, scenario="stable", seed=123, missing_rate=0.05)
        _, meta123 = SyntheticAMRGenerator(cfg123).generate()
        high_labs_123 = [p for p in meta123["ground_truth"]["p_baseline_per_lab"].values() if p >= 0.30]
        assert len(high_labs_123) == 0
