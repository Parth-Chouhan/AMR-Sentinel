"""
tests/test_detector_cusum.py
============================
Comprehensive test suite for the laboratory-specific binomial CUSUM detector.

Covers:
- Configuration and validation
- Baseline estimation from historical calibration period
- Binomial log-likelihood ratio calculations
- Evidence accumulation (Page's CUSUM recursion)
- Alarm threshold signalling
- Stable (no-change) series behavior
- Sustained shift detection
- Heterogeneous laboratory baselines (low vs high prior resistance)
- Small and large sample size behavior
- Missing observations (NaN handling & score carry-forward)
- Zero and invalid counts (zero denominator, negative, numerator > denominator)
- Protection against future-data leakage
- Determinism and reproducibility
- Repeated alert handling (first signal tracking & optional reset)
- Ground-truth separation (prohibition of metadata columns)
- Seamless integration with SyntheticAMRGenerator and DetectorEvaluator
"""

import math
import numpy as np
import pandas as pd
import pytest

from src.detector_cusum import (
    CUSUMDetector,
    CUSUMDetectorConfig,
    DISP_SCORED,
    DISP_SKIPPED,
    DISP_INVALID,
)
from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.evaluator import DetectorEvaluator


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_series(
    lab_id: str = "LAB_01",
    n_months: int = 24,
    n_tested: int = 100,
    p: float = 0.10,
    shift_month: int = None,
    delta: float = 0.15,
) -> pd.DataFrame:
    """Create a synthetic observation series for testing."""
    records = []
    for m in range(n_months):
        prob = p
        if shift_month is not None and m >= shift_month:
            prob = min(0.95, p + delta)
        r = int(round(n_tested * prob))
        records.append({
            "lab_id": lab_id,
            "month": m,
            "n_tested": n_tested,
            "n_resistant": r,
        })
    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# Test 1: Configuration & Validation
# ---------------------------------------------------------------------------


class TestCUSUMConfig:
    """Verify configuration validation and defaults."""

    def test_default_config_valid(self):
        cfg = CUSUMDetectorConfig()
        cfg.validate()
        assert cfg.calibration_months == 12
        assert cfg.delta == 0.10
        assert cfg.h == 8.0
        assert cfg.min_calibration_months == 6
        assert cfg.reset_after_signal is False

    def test_invalid_calibration_months(self):
        with pytest.raises(ValueError, match="calibration_months"):
            CUSUMDetectorConfig(calibration_months=0).validate()

    def test_invalid_delta(self):
        with pytest.raises(ValueError, match="delta"):
            CUSUMDetectorConfig(delta=0.0).validate()
        with pytest.raises(ValueError, match="delta"):
            CUSUMDetectorConfig(delta=1.0).validate()

    def test_invalid_h(self):
        with pytest.raises(ValueError, match="alarm threshold h"):
            CUSUMDetectorConfig(h=0.0).validate()
        with pytest.raises(ValueError, match="alarm threshold h"):
            CUSUMDetectorConfig(h=-2.0).validate()

    def test_invalid_min_calibration_months(self):
        with pytest.raises(ValueError, match="min_calibration_months"):
            CUSUMDetectorConfig(min_calibration_months=0).validate()
        with pytest.raises(ValueError, match="cannot exceed calibration_months"):
            CUSUMDetectorConfig(calibration_months=6, min_calibration_months=7).validate()

    def test_invalid_probability_bounds(self):
        with pytest.raises(ValueError, match="Bounds must satisfy"):
            CUSUMDetectorConfig(p_min=0.5, p_max=0.4).validate()


# ---------------------------------------------------------------------------
# Test 2: Baseline Estimation
# ---------------------------------------------------------------------------


class TestBaselineEstimation:
    """Historical baseline must be estimated strictly from calibration window."""

    def test_baseline_exact_calculation(self):
        df = make_series(n_months=12, n_tested=100, p=0.20)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df)
        assert np.isclose(res["p0_baseline"].iloc[0], 0.20)
        assert np.isclose(res["p1_alternative"].iloc[0], 0.30)

    def test_baseline_excludes_future_observations(self):
        # Months 0-11 at 10% resistance, months 12-23 at 50% resistance
        df = make_series(n_months=24, n_tested=100, p=0.10, shift_month=12, delta=0.40)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df)
        # Baseline should be 0.10, NOT inflated by post-calibration months
        assert np.isclose(res["p0_baseline"].iloc[0], 0.10)
        assert np.isclose(res["p0_baseline"].iloc[15], 0.10)

    def test_baseline_skips_missing_rows(self):
        df = make_series(n_months=12, n_tested=100, p=0.20)
        df.loc[3, "n_tested"] = np.nan
        df.loc[5, "n_resistant"] = np.nan
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, min_calibration_months=6))
        res = det.detect(df)
        # 10 valid months of 100 tested, 20 resistant each = 200/1000 = 0.20
        assert np.isclose(res["p0_baseline"].iloc[0], 0.20)

    def test_baseline_clamps_near_zero_and_one(self):
        # 0 resistant counts
        df_zero = make_series(n_months=12, n_tested=100, p=0.0)
        cfg = CUSUMDetectorConfig(p_min=0.005, p_max=0.995)
        det = CUSUMDetector(cfg)
        res_zero = det.detect(df_zero)
        assert np.isclose(res_zero["p0_baseline"].iloc[0], 0.005)

        # 100% resistant counts
        df_one = make_series(n_months=12, n_tested=100, p=1.0)
        res_one = det.detect(df_one)
        assert np.isclose(res_one["p0_baseline"].iloc[0], 0.995)

    def test_insufficient_calibration_flagged(self):
        # Only 3 months available, but min_calibration_months=6
        df = make_series(n_months=3, n_tested=100, p=0.20)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, min_calibration_months=6))
        res = det.detect(df)
        assert (res["disposition"] == DISP_INVALID).all()
        assert "insufficient calibration data" in res["reason"].iloc[0]


# ---------------------------------------------------------------------------
# Test 3: Log-Likelihood Ratio Calculation
# ---------------------------------------------------------------------------


class TestLogLikelihoodRatio:
    """Binomial log-likelihood ratio formula must be strictly correct."""

    def test_llr_formula_hand_check(self):
        # r = 30, n = 100, p0 = 0.20, p1 = 0.30
        r, n = 30, 100
        p0, p1 = 0.20, 0.30
        expected = r * math.log(p1 / p0) + (n - r) * math.log((1 - p1) / (1 - p0))
        computed = CUSUMDetector._calculate_llr(r, n, p0, p1)
        assert np.isclose(computed, expected)

    def test_llr_positive_for_elevated_resistance(self):
        # p0=0.10, p1=0.20; observed is 25/100 -> higher than p0 and p1 -> LLR strongly positive
        llr = CUSUMDetector._calculate_llr(r=25, n=100, p0=0.10, p1=0.20)
        assert llr > 0

    def test_llr_negative_for_baseline_resistance(self):
        # observed is 10/100 -> at baseline p0 -> LLR should be negative (drift down)
        llr = CUSUMDetector._calculate_llr(r=10, n=100, p0=0.10, p1=0.20)
        assert llr < 0


# ---------------------------------------------------------------------------
# Test 4: Cumulative Score & Evidence Accumulation
# ---------------------------------------------------------------------------


class TestCumulativeScore:
    """Score must accumulate S_t = max(0, S_(t-1) + L_t)."""

    def test_score_zero_during_calibration(self):
        df = make_series(n_months=12, n_tested=100, p=0.20)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df)
        assert (res["cusum_score"] == 0.0).all()
        assert (res["alert"] == False).all()

    def test_score_floor_at_zero(self):
        # 12 calibration months at 0.10, then 12 monitoring months at 0.05 (even lower)
        df_cal = make_series(n_months=12, n_tested=100, p=0.10)
        df_mon = pd.DataFrame([{
            "lab_id": "LAB_01",
            "month": 12 + i,
            "n_tested": 100,
            "n_resistant": 5,
        } for i in range(12)])
        df = pd.concat([df_cal, df_mon], ignore_index=True)

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10))
        res = det.detect(df)
        # S_t should never be negative
        assert (res["cusum_score"] >= 0.0).all()
        # With negative L_t every month, scores should remain 0
        assert (res.loc[res["month"] >= 12, "cusum_score"] == 0.0).all()

    def test_score_accumulates_on_sustained_shift(self):
        df_cal = make_series(n_months=12, n_tested=100, p=0.10)
        df_mon = pd.DataFrame([{
            "lab_id": "LAB_01",
            "month": 12 + i,
            "n_tested": 100,
            "n_resistant": 30,  # 30% resistance vs baseline 10%
        } for i in range(10)])
        df = pd.concat([df_cal, df_mon], ignore_index=True)

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        res = det.detect(df)
        mon_scores = res.loc[res["month"] >= 12, "cusum_score"].tolist()
        # Scores should strictly increase
        for prev, curr in zip(mon_scores[:-1], mon_scores[1:]):
            assert curr > prev


# ---------------------------------------------------------------------------
# Test 5: Signal Generation & Alarm Threshold
# ---------------------------------------------------------------------------


class TestSignalGeneration:
    """Alerts must be raised when S_t >= h."""

    def test_alert_fires_when_exceeding_h(self):
        df = make_series(n_months=24, n_tested=200, p=0.10, shift_month=14, delta=0.20)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=5.0))
        res = det.detect(df)

        alerts = res[res["alert"] == True]
        assert not alerts.empty
        # Every alert row must have cusum_score >= h
        assert (alerts["cusum_score"] >= 5.0).all()

    def test_no_alert_when_below_h(self):
        df = make_series(n_months=24, n_tested=200, p=0.10, shift_month=14, delta=0.20)
        # Impossibly high threshold
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=500.0))
        res = det.detect(df)
        assert (res["alert"] == False).all()


# ---------------------------------------------------------------------------
# Test 6: Stable Series (No False Alerts)
# ---------------------------------------------------------------------------


class TestStableScenario:
    """Under no change, CUSUM should produce zero or near-zero alerts."""

    def test_stable_series_produces_zero_alerts(self):
        # 36 months of stable 15% resistance
        df = make_series(n_months=36, n_tested=200, p=0.15)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        res = det.detect(df)
        assert res["alert"].sum() == 0


# ---------------------------------------------------------------------------
# Test 7: Heterogeneous Baselines (The Core Advantage)
# ---------------------------------------------------------------------------


class TestDifferentBaselines:
    """
    Demonstrate that CUSUM detects shifts in laboratories with low baselines
    that would NEVER be detected by a global 0.30 fixed threshold.
    """

    def test_low_baseline_shift_detected_by_cusum(self):
        # Laboratory baseline is 5% (0.05). Shifts to 20% (0.20) at month 18.
        # Under fixed threshold 0.30: 0.20 < 0.30 -> NEVER triggers an alert (missed!)
        # Under CUSUM: baseline estimated at 0.05, 0.20 is +0.15 above baseline -> DETECTED!
        df = make_series(n_months=36, n_tested=200, p=0.05, shift_month=18, delta=0.15)

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        res = det.detect(df)

        post_shift_alerts = res[(res["month"] >= 18) & (res["alert"] == True)]
        assert not post_shift_alerts.empty
        first_alert = post_shift_alerts.iloc[0]["month"]
        assert 18 <= first_alert <= 22  # Quick detection!

    def test_high_baseline_does_not_false_alarm(self):
        # Laboratory baseline is 35% (0.35). Remains stable at 0.35 for 36 months.
        # Under fixed threshold 0.30: 0.35 > 0.30 -> CONSTANT FALSE ALERTS every month!
        # Under CUSUM: baseline estimated at 0.35, remains at baseline -> ZERO false alerts!
        df = make_series(n_months=36, n_tested=200, p=0.35)

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        res = det.detect(df)
        assert res["alert"].sum() == 0


# ---------------------------------------------------------------------------
# Test 8: Small vs Large Sample Sizes
# ---------------------------------------------------------------------------


class TestSampleSizes:
    """Sample size affects evidence weight (LLR scaling)."""

    def test_larger_sample_size_yields_higher_llr(self):
        llr_small = CUSUMDetector._calculate_llr(r=3, n=10, p0=0.10, p1=0.20)
        llr_large = CUSUMDetector._calculate_llr(r=300, n=1000, p0=0.10, p1=0.20)
        # Same proportion 30%, but large sample has 100x more statistical evidence
        assert llr_large > llr_small
        assert np.isclose(llr_large, 100.0 * llr_small)


# ---------------------------------------------------------------------------
# Test 9: Missing Observations
# ---------------------------------------------------------------------------


class TestMissingObservations:
    """Missing observations must be skipped and carry forward score."""

    def test_nan_observation_skipped_and_carries_score(self):
        df = make_series(n_months=20, n_tested=100, p=0.10, shift_month=14, delta=0.20)
        # Inject NaN at month 16
        df.loc[16, "n_tested"] = np.nan

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        res = det.detect(df)

        row_15 = res.loc[res["month"] == 15].iloc[0]
        row_16 = res.loc[res["month"] == 16].iloc[0]

        assert row_16["disposition"] == DISP_SKIPPED
        assert bool(row_16["alert"]) is False
        assert np.isclose(row_16["cusum_score"], row_15["cusum_score"])


# ---------------------------------------------------------------------------
# Test 10: Zero and Invalid Counts
# ---------------------------------------------------------------------------


class TestZeroAndInvalidCounts:
    """Invalid data must be marked as invalid without breaking execution."""

    def test_zero_denominator_handled(self):
        df = make_series(n_months=15, n_tested=100, p=0.10)
        df.loc[13, "n_tested"] = 0
        df.loc[13, "n_resistant"] = 0

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df)
        r13 = res.loc[res["month"] == 13].iloc[0]
        assert r13["disposition"] == DISP_INVALID
        assert "zero denominator" in r13["reason"]
        assert bool(r13["alert"]) is False

    def test_negative_denominator_handled(self):
        df = make_series(n_months=15, n_tested=100, p=0.10)
        df.loc[13, "n_tested"] = -5

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df)
        r13 = res.loc[res["month"] == 13].iloc[0]
        assert r13["disposition"] == DISP_INVALID
        assert "negative denominator" in r13["reason"]

    def test_resistant_greater_than_tested_handled(self):
        df = make_series(n_months=15, n_tested=100, p=0.10)
        df.loc[13, "n_resistant"] = 150

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df)
        r13 = res.loc[res["month"] == 13].iloc[0]
        assert r13["disposition"] == DISP_INVALID
        assert "exceeds tested count" in r13["reason"]


# ---------------------------------------------------------------------------
# Test 11: Future Data Leakage Protection
# ---------------------------------------------------------------------------


class TestNoFutureLeakage:
    """Scoring month t must depend ONLY on data up to month t."""

    def test_future_observations_do_not_alter_past_scores(self):
        df_base = make_series(n_months=20, n_tested=100, p=0.10)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res_base = det.detect(df_base)

        # Create alternative dataset with massive future spike in months 21-30
        df_future = pd.concat([
            df_base,
            make_series(n_months=10, n_tested=100, p=0.90).assign(month=lambda d: d["month"] + 20)
        ], ignore_index=True)

        res_future = det.detect(df_future)

        # Scores for months 0-19 must be bitwise identical
        scores_base = res_base["cusum_score"].tolist()
        scores_future = res_future.iloc[:20]["cusum_score"].tolist()
        assert np.allclose(scores_base, scores_future)


# ---------------------------------------------------------------------------
# Test 12: Reproducibility & Row Order
# ---------------------------------------------------------------------------


class TestReproducibility:
    """Repeated calls must produce deterministic outputs and preserve order."""

    def test_deterministic_output(self):
        df = make_series(n_months=24, n_tested=100, p=0.15)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res1 = det.detect(df)
        res2 = det.detect(df)
        pd.testing.assert_frame_equal(res1, res2)

    def test_preserves_shuffled_input_order(self):
        df = make_series(n_months=20, n_tested=100, p=0.15)
        shuffled = df.sample(frac=1.0, random_state=42)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(shuffled)
        # Index and months should match shuffled exactly
        assert list(res["month"]) == list(shuffled["month"])


# ---------------------------------------------------------------------------
# Test 13: Repeated Alert Handling
# ---------------------------------------------------------------------------


class TestRepeatedAlerts:
    """First signal vs sustained alert tracking."""

    def test_first_signal_flagged_correctly(self):
        df = make_series(n_months=24, n_tested=200, p=0.10, shift_month=14, delta=0.20)
        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=5.0))
        res = det.detect(df)

        alerts = res[res["alert"] == True]
        assert not alerts.empty
        # First alert row has is_first_signal=True
        assert bool(alerts.iloc[0]["is_first_signal"]) is True
        first_m = alerts.iloc[0]["month"]
        assert alerts.iloc[0]["signal_month"] == first_m

        # If there are subsequent alerts, is_first_signal is False but signal_month matches
        if len(alerts) > 1:
            for _, r in alerts.iloc[1:].iterrows():
                assert bool(r["is_first_signal"]) is False
                assert r["signal_month"] == first_m
                assert "sustained signal" in r["reason"]

    def test_reset_after_signal_option(self):
        df = make_series(n_months=24, n_tested=200, p=0.10, shift_month=14, delta=0.20)
        # Without reset
        det_no_reset = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=5.0, reset_after_signal=False))
        res_no_reset = det_no_reset.detect(df)

        # With reset
        det_reset = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=5.0, reset_after_signal=True))
        res_reset = det_reset.detect(df)

        # At month 15 (after signal at month 14), score without reset accumulates further,
        # while score with reset started fresh from 0
        score_no_reset_15 = res_no_reset.loc[res_no_reset["month"] == 15, "cusum_score"].iloc[0]
        score_reset_15 = res_reset.loc[res_reset["month"] == 15, "cusum_score"].iloc[0]
        assert score_reset_15 < score_no_reset_15


# ---------------------------------------------------------------------------
# Test 14: Ground Truth Separation
# ---------------------------------------------------------------------------


class TestGroundTruthSeparation:
    """Detector must reject input containing ground-truth metadata columns."""

    def test_rejects_p_baseline(self):
        df = make_series(n_months=12)
        df["p_baseline"] = 0.10
        det = CUSUMDetector()
        with pytest.raises(ValueError, match="ground-truth columns"):
            det.detect(df)

    def test_rejects_change_point(self):
        df = make_series(n_months=12)
        df["change_point"] = 18
        det = CUSUMDetector()
        with pytest.raises(ValueError, match="ground-truth columns"):
            det.detect(df)


# ---------------------------------------------------------------------------
# Test 15: Integration with Generator & Evaluator
# ---------------------------------------------------------------------------


class TestIntegrationWithGeneratorAndEvaluator:
    """Seamless pipeline test: SyntheticAMRGenerator -> CUSUM -> DetectorEvaluator."""

    def test_pipeline_stable_scenario(self):
        gen = SyntheticAMRGenerator(GeneratorConfig(scenario="stable", seed=42, missing_rate=0.05))
        obs, meta = gen.generate()

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        results = det.detect(obs[["lab_id", "month", "n_tested", "n_resistant"]])

        evaluator = DetectorEvaluator(detection_window_months=12)
        eval_res = evaluator.evaluate_stable(results, meta, seed=42, detector_name="cusum")

        assert eval_res.n_total_rows == 360
        assert eval_res.n_scored_rows == 348
        assert eval_res.n_skipped_rows == 12
        assert eval_res.false_alert_rate_per_lab_month == 0.0  # Perfect specificity!
        assert eval_res.detector_name == "cusum"

    def test_pipeline_shift_scenario(self):
        gen = SyntheticAMRGenerator(GeneratorConfig(
            scenario="sustained_shift",
            seed=42,
            change_point=18,
            delta=0.15,
            missing_rate=0.05,
        ))
        obs, meta = gen.generate()

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, delta=0.10, h=8.0))
        results = det.detect(obs[["lab_id", "month", "n_tested", "n_resistant"]])

        evaluator = DetectorEvaluator(detection_window_months=12)
        eval_res = evaluator.evaluate_shift(results, meta, seed=42, detector_name="cusum")

        assert eval_res.n_total_rows == 360
        assert eval_res.n_scored_rows == 348
        assert eval_res.alert_rate_pre_shift == 0.0  # Zero pre-shift false alarms!
        assert eval_res.detection_sensitivity == 1.0  # 100% lab detection!
        assert eval_res.missed_shift_rate == 0.0
        assert eval_res.median_detection_delay_months is not None
        assert eval_res.median_detection_delay_months <= 1.0  # Rapid detection!
        assert eval_res.detector_name == "cusum"
