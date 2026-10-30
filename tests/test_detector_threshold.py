"""
tests/test_detector_threshold.py
=================================
Unit tests for the fixed-threshold baseline detector.

ALL DATA IN THESE TESTS IS ENTIRELY SYNTHETIC.

Run:
    pytest tests/ -v

These tests are additive — they do not modify or replace any tests in
test_generator.py. The original 51 tests remain untouched.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.detector_threshold import (
    FixedThresholdDetector,
    ThresholdDetectorConfig,
    DISP_SCORED,
    DISP_SKIPPED,
    DISP_INVALID,
)
from src.generator import GeneratorConfig, SyntheticAMRGenerator

# ---------------------------------------------------------------------------
# Helper builders
# ---------------------------------------------------------------------------

THRESHOLD = 0.30  # default threshold used throughout unless overridden


def make_detector(threshold: float = THRESHOLD) -> FixedThresholdDetector:
    cfg = ThresholdDetectorConfig(threshold=threshold)
    cfg.validate()
    return FixedThresholdDetector(cfg)


def make_obs_row(
    lab_id: str = "LAB_01",
    month: int = 0,
    n_tested=100,
    n_resistant=20,
    scenario: str = "stable",
) -> pd.DataFrame:
    """Create a single-row observations DataFrame."""
    return pd.DataFrame(
        [
            {
                "lab_id": lab_id,
                "month": month,
                "n_tested": n_tested,
                "n_resistant": n_resistant,
                "scenario": scenario,
            }
        ]
    )


def make_obs(rows: list[dict]) -> pd.DataFrame:
    """Build an observations DataFrame from a list of dicts."""
    return pd.DataFrame(rows)


def make_synthetic_stable(seed: int = 0, missing_rate: float = 0.0) -> pd.DataFrame:
    cfg = GeneratorConfig(
        n_labs=5,
        n_months=12,
        scenario="stable",
        seed=seed,
        missing_rate=missing_rate,
    )
    gen = SyntheticAMRGenerator(cfg)
    obs, _ = gen.generate()
    return obs


def make_synthetic_shift(
    seed: int = 0,
    change_point: int = 6,
    delta: float = 0.20,
    missing_rate: float = 0.0,
) -> tuple[pd.DataFrame, dict]:
    cfg = GeneratorConfig(
        n_labs=5,
        n_months=12,
        scenario="sustained_shift",
        seed=seed,
        change_point=change_point,
        delta=delta,
        missing_rate=missing_rate,
    )
    gen = SyntheticAMRGenerator(cfg)
    return gen.generate()


# ---------------------------------------------------------------------------
# Test 1 — Configuration validation
# ---------------------------------------------------------------------------


class TestThresholdConfig:
    """ThresholdDetectorConfig must reject invalid thresholds."""

    def test_valid_threshold_accepted(self):
        cfg = ThresholdDetectorConfig(threshold=0.25)
        cfg.validate()  # should not raise

    def test_threshold_zero_rejected(self):
        with pytest.raises(ValueError, match="threshold"):
            ThresholdDetectorConfig(threshold=0.0).validate()

    def test_threshold_negative_rejected(self):
        with pytest.raises(ValueError, match="threshold"):
            ThresholdDetectorConfig(threshold=-0.1).validate()

    def test_threshold_above_one_rejected(self):
        with pytest.raises(ValueError, match="threshold"):
            ThresholdDetectorConfig(threshold=1.1).validate()

    def test_threshold_exactly_one_accepted(self):
        cfg = ThresholdDetectorConfig(threshold=1.0)
        cfg.validate()  # boundary: 1.0 is valid


# ---------------------------------------------------------------------------
# Test 2 — Below, at, and above threshold
# ---------------------------------------------------------------------------


class TestThresholdComparisons:
    """Core scoring: below / equal to / above threshold."""

    def test_below_threshold_no_alert(self):
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=100, n_resistant=20)  # 0.20 < 0.30
        result = det.detect(obs)
        assert result.loc[0, "alert"] is False or result.loc[0, "alert"] == False
        assert result.loc[0, "disposition"] == DISP_SCORED
        assert result.loc[0, "observed_proportion"] == pytest.approx(0.20)

    def test_at_threshold_triggers_alert(self):
        """Proportion exactly equal to threshold must trigger alert."""
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=100, n_resistant=30)  # 0.30 == 0.30
        result = det.detect(obs)
        assert result.loc[0, "alert"] == True
        assert result.loc[0, "disposition"] == DISP_SCORED
        assert result.loc[0, "observed_proportion"] == pytest.approx(0.30)

    def test_above_threshold_triggers_alert(self):
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=100, n_resistant=45)  # 0.45 > 0.30
        result = det.detect(obs)
        assert result.loc[0, "alert"] == True
        assert result.loc[0, "disposition"] == DISP_SCORED
        assert result.loc[0, "observed_proportion"] == pytest.approx(0.45)

    def test_proportion_stored_correctly(self):
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=200, n_resistant=50)  # 0.25
        result = det.detect(obs)
        assert result.loc[0, "observed_proportion"] == pytest.approx(50 / 200)

    def test_threshold_stored_in_result(self):
        det = make_detector(threshold=0.25)
        obs = make_obs_row(n_tested=100, n_resistant=10)
        result = det.detect(obs)
        assert result.loc[0, "threshold"] == pytest.approx(0.25)

    def test_alert_reason_present_when_alerted(self):
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=100, n_resistant=50)
        result = det.detect(obs)
        assert result.loc[0, "alert"] == True
        assert len(result.loc[0, "reason"]) > 0

    def test_no_alert_reason_empty_when_not_alerted(self):
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=100, n_resistant=10)
        result = det.detect(obs)
        assert result.loc[0, "alert"] == False
        assert result.loc[0, "reason"] == ""

    def test_zero_resistant_no_alert(self):
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=100, n_resistant=0)
        result = det.detect(obs)
        assert result.loc[0, "alert"] == False
        assert result.loc[0, "observed_proportion"] == pytest.approx(0.0)

    def test_all_resistant_triggers_alert(self):
        """n_resistant == n_tested → proportion = 1.0 → always alert."""
        det = make_detector(threshold=0.30)
        obs = make_obs_row(n_tested=50, n_resistant=50)
        result = det.detect(obs)
        assert result.loc[0, "alert"] == True
        assert result.loc[0, "observed_proportion"] == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# Test 3 — Zero denominators and impossible counts
# ---------------------------------------------------------------------------


class TestInvalidInputRows:
    """Rows with zero denominators or impossible counts must be INVALID."""

    def test_zero_denominator_is_invalid(self):
        det = make_detector()
        obs = make_obs_row(n_tested=0, n_resistant=0)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_INVALID
        assert result.loc[0, "alert"] == False
        assert "zero denominator" in result.loc[0, "reason"].lower()

    def test_negative_denominator_is_invalid(self):
        det = make_detector()
        obs = make_obs_row(n_tested=-5, n_resistant=2)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_INVALID
        assert result.loc[0, "alert"] == False
        assert "negative" in result.loc[0, "reason"].lower()

    def test_resistant_exceeds_tested_is_invalid(self):
        det = make_detector()
        obs = make_obs_row(n_tested=100, n_resistant=150)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_INVALID
        assert result.loc[0, "alert"] == False
        assert "exceeds" in result.loc[0, "reason"].lower()

    def test_negative_resistant_is_invalid(self):
        det = make_detector()
        obs = make_obs_row(n_tested=100, n_resistant=-1)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_INVALID
        assert result.loc[0, "alert"] == False

    def test_invalid_rows_have_nan_proportion(self):
        det = make_detector()
        obs = make_obs_row(n_tested=0, n_resistant=0)
        result = det.detect(obs)
        assert pd.isna(result.loc[0, "observed_proportion"])


# ---------------------------------------------------------------------------
# Test 4 — Missing data (NaN rows)
# ---------------------------------------------------------------------------


class TestMissingRows:
    """Rows with NaN n_tested or n_resistant must be SKIPPED, never alerted."""

    def test_nan_tested_is_skipped(self):
        det = make_detector()
        obs = make_obs_row(n_tested=np.nan, n_resistant=20)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_SKIPPED
        assert result.loc[0, "alert"] == False

    def test_nan_resistant_is_skipped(self):
        det = make_detector()
        obs = make_obs_row(n_tested=100, n_resistant=np.nan)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_SKIPPED
        assert result.loc[0, "alert"] == False

    def test_both_nan_is_skipped(self):
        det = make_detector()
        obs = make_obs_row(n_tested=np.nan, n_resistant=np.nan)
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_SKIPPED
        assert result.loc[0, "alert"] == False

    def test_skipped_rows_have_nan_proportion(self):
        det = make_detector()
        obs = make_obs_row(n_tested=np.nan, n_resistant=np.nan)
        result = det.detect(obs)
        assert pd.isna(result.loc[0, "observed_proportion"])

    def test_skipped_reason_mentions_missing(self):
        det = make_detector()
        obs = make_obs_row(n_tested=np.nan, n_resistant=np.nan)
        result = det.detect(obs)
        assert "missing" in result.loc[0, "reason"].lower()

    def test_mixed_missing_and_valid_rows(self):
        """Missing rows should not affect the scoring of valid rows."""
        det = make_detector(threshold=0.30)
        obs = make_obs(
            [
                {"lab_id": "LAB_01", "month": 0, "n_tested": np.nan, "n_resistant": np.nan, "scenario": "stable"},
                {"lab_id": "LAB_01", "month": 1, "n_tested": 100, "n_resistant": 40, "scenario": "stable"},
            ]
        )
        result = det.detect(obs)
        assert result.loc[0, "disposition"] == DISP_SKIPPED
        assert result.loc[1, "disposition"] == DISP_SCORED
        assert result.loc[1, "alert"] == True


# ---------------------------------------------------------------------------
# Test 5 — Missing required columns
# ---------------------------------------------------------------------------


class TestMissingColumns:
    """Detector must raise ValueError when required columns are absent."""

    @pytest.mark.parametrize("col", ["lab_id", "month", "n_tested", "n_resistant"])
    def test_missing_column_raises(self, col: str):
        det = make_detector()
        obs = make_obs_row()
        obs = obs.drop(columns=[col])
        with pytest.raises(ValueError, match=col):
            det.detect(obs)

    def test_ground_truth_column_raises(self):
        """Passing a known ground-truth column must raise ValueError."""
        det = make_detector()
        obs = make_obs_row()
        obs["change_point"] = 6  # simulate leaked ground truth
        with pytest.raises(ValueError, match="ground-truth"):
            det.detect(obs)

    def test_ground_truth_delta_raises(self):
        det = make_detector()
        obs = make_obs_row()
        obs["delta"] = 0.15
        with pytest.raises(ValueError, match="ground-truth"):
            det.detect(obs)

    def test_scenario_column_allowed(self):
        """The scenario column is allowed as it is part of the observation schema."""
        det = make_detector()
        obs = make_obs_row(scenario="stable")
        result = det.detect(obs)  # must not raise
        assert len(result) == 1


# ---------------------------------------------------------------------------
# Test 6 — Multiple laboratories and months
# ---------------------------------------------------------------------------


class TestMultipleLabsAndMonths:
    """Detector must handle all labs and months correctly and independently."""

    def test_result_row_count_matches_input(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=1, missing_rate=0.0)
        result = det.detect(obs)
        assert len(result) == len(obs)

    def test_all_labs_present_in_result(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=1, missing_rate=0.0)
        result = det.detect(obs)
        assert set(result["lab_id"].unique()) == set(obs["lab_id"].unique())

    def test_all_months_present_per_lab(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=1, missing_rate=0.0)
        result = det.detect(obs)
        for lab in result["lab_id"].unique():
            lab_months = set(result[result["lab_id"] == lab]["month"].tolist())
            expected_months = set(obs[obs["lab_id"] == lab]["month"].tolist())
            assert lab_months == expected_months

    def test_each_lab_scored_independently(self):
        """
        Construct two labs where only one exceeds the threshold.
        Verify only the correct lab fires an alert.
        """
        det = make_detector(threshold=0.30)
        obs = make_obs(
            [
                {"lab_id": "LAB_01", "month": 0, "n_tested": 100, "n_resistant": 20, "scenario": "stable"},
                {"lab_id": "LAB_02", "month": 0, "n_tested": 100, "n_resistant": 50, "scenario": "stable"},
            ]
        )
        result = det.detect(obs)
        lab1 = result[result["lab_id"] == "LAB_01"].iloc[0]
        lab2 = result[result["lab_id"] == "LAB_02"].iloc[0]
        assert lab1["alert"] == False
        assert lab2["alert"] == True

    def test_result_preserves_lab_id_and_month(self):
        det = make_detector()
        obs = make_obs(
            [
                {"lab_id": "LAB_03", "month": 7, "n_tested": 100, "n_resistant": 10, "scenario": "stable"},
            ]
        )
        result = det.detect(obs)
        assert result.loc[0, "lab_id"] == "LAB_03"
        assert result.loc[0, "month"] == 7

    def test_output_columns_complete(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=2)
        result = det.detect(obs)
        expected_cols = {
            "lab_id", "month", "n_tested", "n_resistant",
            "observed_proportion", "threshold", "alert",
            "disposition", "reason",
        }
        assert expected_cols.issubset(set(result.columns)), (
            f"Missing columns: {expected_cols - set(result.columns)}"
        )


# ---------------------------------------------------------------------------
# Test 7 — Reproducibility
# ---------------------------------------------------------------------------


class TestDetectorReproducibility:
    """Detector is deterministic: same input → same output."""

    def test_same_input_same_output(self):
        det = make_detector(threshold=0.25)
        obs = make_synthetic_stable(seed=42, missing_rate=0.0)
        result1 = det.detect(obs)
        result2 = det.detect(obs)
        pd.testing.assert_frame_equal(result1, result2)

    def test_same_config_same_output(self):
        obs = make_synthetic_stable(seed=7)
        det1 = make_detector(threshold=0.30)
        det2 = make_detector(threshold=0.30)
        r1 = det1.detect(obs)
        r2 = det2.detect(obs)
        pd.testing.assert_frame_equal(r1, r2)

    def test_different_threshold_different_alerts(self):
        obs = make_synthetic_stable(seed=10, missing_rate=0.0)
        det_low = make_detector(threshold=0.05)   # very sensitive
        det_high = make_detector(threshold=0.99)  # very insensitive
        r_low = det_low.detect(obs)
        r_high = det_high.detect(obs)
        # Low threshold should fire more alerts than high
        assert r_low["alert"].sum() >= r_high["alert"].sum()


# ---------------------------------------------------------------------------
# Test 8 — Stable synthetic dataset
# ---------------------------------------------------------------------------


class TestOnStableDataset:
    """
    Run the detector on a zero-missing-rate stable dataset.
    Stable scenario has no introduced shift; alerts occur only when
    natural sampling variability exceeds the threshold.
    """

    def test_all_rows_scored_when_no_missing(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=0, missing_rate=0.0)
        result = det.detect(obs)
        assert (result["disposition"] == DISP_SCORED).all(), (
            "All rows should be scored when missing_rate=0"
        )

    def test_proportions_in_unit_interval(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=0, missing_rate=0.0)
        result = det.detect(obs)
        scored = result[result["disposition"] == DISP_SCORED]
        assert (scored["observed_proportion"] >= 0.0).all()
        assert (scored["observed_proportion"] <= 1.0).all()

    def test_alert_column_is_boolean(self):
        det = make_detector()
        obs = make_synthetic_stable(seed=0)
        result = det.detect(obs)
        # alert should contain only True/False, not strings or ints
        assert result["alert"].dtype == bool or set(result["alert"].unique()).issubset(
            {True, False}
        )

    def test_skipped_rows_match_missing_in_input(self):
        """With missing_rate > 0, skipped rows must correspond to NaN rows in input."""
        det = make_detector()
        obs = make_synthetic_stable(seed=5, missing_rate=0.10)
        result = det.detect(obs)
        input_missing_count = obs["n_tested"].isna().sum()
        skipped_count = (result["disposition"] == DISP_SKIPPED).sum()
        assert skipped_count == input_missing_count, (
            f"Expected {input_missing_count} skipped rows, got {skipped_count}"
        )

    def test_stable_alert_rate_reasonable(self):
        """
        On a stable dataset with mean resistance ~0.20 (Beta(2,8)),
        a 0.40 threshold should produce a moderate but not extreme alert rate.
        This is a sanity check, not a calibration claim.
        """
        det = make_detector(threshold=0.40)
        obs = make_synthetic_stable(seed=99, missing_rate=0.0)
        result = det.detect(obs)
        scored = result[result["disposition"] == DISP_SCORED]
        alert_rate = scored["alert"].mean()
        # With mean p≈0.20 and vol≈200, very few rows should exceed 0.40
        assert alert_rate < 0.20, (
            f"Alert rate {alert_rate:.3f} seems too high for stable low-resistance data"
        )


# ---------------------------------------------------------------------------
# Test 9 — Simulated-shift dataset
# ---------------------------------------------------------------------------


class TestOnShiftDataset:
    """
    Run the detector on a sustained-shift dataset.

    NOTE: This test uses threshold crossings as a signal of detection.
    It does NOT access ground-truth metadata as a detector input.
    The change_point from metadata is used only to EVALUATE results
    after detection, never to drive the detector itself.
    """

    def test_no_ground_truth_used_in_detection(self):
        """
        Confirm that the detector never receives shift metadata.
        Only 'lab_id', 'month', 'n_tested', 'n_resistant', 'scenario'
        are passed.
        """
        det = make_detector(threshold=0.30)
        obs, _meta = make_synthetic_shift(seed=1, change_point=6, delta=0.20)
        # Pass only observation columns — no metadata at all
        result = det.detect(obs[["lab_id", "month", "n_tested", "n_resistant", "scenario"]])
        assert "change_point" not in result.columns
        assert "delta" not in result.columns

    def test_post_shift_alerts_not_below_pre_shift_alerts(self):
        """
        With a large delta and large sample size, post-shift months should
        produce at least as many alerts as pre-shift months.
        This is probabilistic; use generous parameters to reduce flakiness.
        Uses metadata only AFTER detection for evaluation, not as input.
        """
        cfg = GeneratorConfig(
            n_labs=10,
            n_months=24,
            scenario="sustained_shift",
            seed=42,
            alpha_shape=2.0,
            beta_shape=8.0,
            vol_mean=500.0,
            change_point=12,
            delta=0.25,
            missing_rate=0.0,
        )
        gen = SyntheticAMRGenerator(cfg)
        obs, meta = gen.generate()

        det = make_detector(threshold=0.30)
        result = det.detect(obs)

        # Use metadata ONLY for post-hoc evaluation split, not as detector input
        cp = meta["ground_truth"]["change_point_month"]
        pre_alerts = result[result["month"] < cp]["alert"].sum()
        post_alerts = result[result["month"] >= cp]["alert"].sum()

        assert post_alerts >= pre_alerts, (
            f"Expected post-shift alerts ({post_alerts}) >= "
            f"pre-shift alerts ({pre_alerts})"
        )

    def test_shift_dataset_result_row_count(self):
        obs, _ = make_synthetic_shift(seed=0, missing_rate=0.0)
        det = make_detector()
        result = det.detect(obs)
        assert len(result) == len(obs)

    def test_shift_dataset_skipped_matches_missing(self):
        obs, _ = make_synthetic_shift(seed=3, missing_rate=0.10)
        det = make_detector()
        result = det.detect(obs)
        expected_skipped = obs["n_tested"].isna().sum()
        actual_skipped = (result["disposition"] == DISP_SKIPPED).sum()
        assert actual_skipped == expected_skipped
