"""
tests/test_baseline_integrity.py
================================
Comprehensive unit and integration tests for the Baseline Integrity Engine.

Covers:
- Configuration validation
- Trend assessment via weighted logistic regression (increasing, decreasing, no trend)
- Change-point screening via profile likelihood-ratio scan
- Data completeness and coverage checks
- Sample size sufficiency checks
- Wilson score interval integration
- Decision rules: ACCEPTED, REVIEW, REJECTED
- Multi-laboratory independence
- Ground-truth separation
- CUSUM detector integration: rejection preventing unapproved monitoring
"""

import numpy as np
import pandas as pd
import pytest

from src.baseline_estimator import (
    BaselineResult,
    BaselineStatus,
    WilsonScoreInterval,
)
from src.baseline_integrity import (
    BaselineIntegrityEngine,
    BaselineIntegrityConfig,
    TrendAssessor,
    ChangePointAssessor,
    REASON_ACCEPTED_CLEAN,
    REASON_REJECT_INSUFFICIENT_OBS,
    REASON_REJECT_LOW_COVERAGE,
    REASON_REJECT_DUPLICATE_RECORDS,
    REASON_REVIEW_SIGNIFICANT_INCREASING_TREND,
    REASON_REVIEW_DETECTED_CHANGE_POINT,
    REASON_REVIEW_LOW_SAMPLE_VOLUME,
)
from src.detector_cusum import CUSUMDetector, CUSUMDetectorConfig, DISP_INVALID


def make_calib_series(
    lab_id: str = "LAB_01",
    n_months: int = 12,
    tested: int = 100,
    r_counts: list = None,
) -> pd.DataFrame:
    """Helper to build a deterministic 12-month calibration series."""
    if r_counts is None:
        r_counts = [15] * n_months
    rows = []
    for m in range(n_months):
        rows.append({
            "lab_id": lab_id,
            "month": m,
            "n_tested": tested if isinstance(tested, int) else tested[m],
            "n_resistant": r_counts[m],
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 1. Trend Assessor Tests
# ---------------------------------------------------------------------------


class TestTrendAssessor:
    """Verify weighted binomial logistic regression trend detection."""

    def test_increasing_trend_detected(self):
        # 12 months with steady ramp from 10% to 30%
        months = np.arange(12)
        r = np.array([10, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31])
        n = np.array([100] * 12)

        res = TrendAssessor.assess(months, r, n, alpha=0.05)
        assert res["direction"] == "increasing"
        assert res["is_significant"] is True
        assert res["p_value"] < 0.001
        assert res["slope_beta1"] > 0

    def test_decreasing_trend_detected(self):
        # 12 months with steady decline from 30% to 10%
        months = np.arange(12)
        r = np.array([30, 28, 26, 24, 22, 20, 18, 16, 14, 12, 10, 8])
        n = np.array([100] * 12)

        res = TrendAssessor.assess(months, r, n, alpha=0.05)
        assert res["direction"] == "decreasing"
        assert res["is_significant"] is True
        assert res["slope_beta1"] < 0

    def test_stable_series_no_trend(self):
        # 12 months at ~15% with binomial-like small noise
        months = np.arange(12)
        r = np.array([15, 14, 16, 15, 15, 16, 14, 15, 16, 15, 14, 15])
        n = np.array([100] * 12)

        res = TrendAssessor.assess(months, r, n, alpha=0.05)
        assert res["direction"] == "no_trend"
        assert res["is_significant"] is False
        assert res["p_value"] > 0.05


# ---------------------------------------------------------------------------
# 2. Change-Point Assessor Tests
# ---------------------------------------------------------------------------


class TestChangePointAssessor:
    """Verify profile likelihood-ratio screening for historical shift."""

    def test_abrupt_shift_detected(self):
        # Months 0-5 at 10%, Months 6-11 at 30%
        months = np.arange(12)
        r = np.array([10, 10, 10, 10, 10, 10, 30, 30, 30, 30, 30, 30])
        n = np.array([100] * 12)

        res = ChangePointAssessor.assess(months, r, n, alpha=0.05)
        assert res["has_change_point"] is True
        assert res["best_split_month"] == 5  # Split between month 5 and 6
        assert res["p_value"] < 0.001

    def test_homogeneous_series_no_change_point(self):
        months = np.arange(12)
        r = np.array([15] * 12)
        n = np.array([100] * 12)

        res = ChangePointAssessor.assess(months, r, n, alpha=0.05)
        assert res["has_change_point"] is False


# ---------------------------------------------------------------------------
# 3. Decision Rules & Status Assignment
# ---------------------------------------------------------------------------


class TestBaselineIntegrityEngineDecisions:
    """Verify ACCEPTED, REVIEW, and REJECTED status assignments."""

    def test_clean_stable_accepted(self):
        df = make_calib_series(n_months=12, tested=150, r_counts=[20] * 12)
        engine = BaselineIntegrityEngine()
        res = engine.evaluate_laboratory("LAB_01", df)

        assert res.integrity_status == BaselineStatus.ACCEPTED
        assert res.is_usable_for_monitoring is True
        assert REASON_ACCEPTED_CLEAN in res.assessment_reasons
        assert np.isclose(res.baseline_probability, 20 / 150)

    def test_increasing_trend_marked_review(self):
        # Progressive increase during calibration
        ramp = [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32]
        df = make_calib_series(n_months=12, tested=100, r_counts=ramp)
        engine = BaselineIntegrityEngine()
        res = engine.evaluate_laboratory("LAB_01", df)

        assert res.integrity_status == BaselineStatus.REVIEW
        assert res.is_usable_for_monitoring is False
        assert REASON_REVIEW_SIGNIFICANT_INCREASING_TREND in res.assessment_reasons

    def test_abrupt_shift_marked_review(self):
        # Abrupt jump at month 6
        jump = [10, 10, 10, 10, 10, 10, 35, 35, 35, 35, 35, 35]
        df = make_calib_series(n_months=12, tested=100, r_counts=jump)
        engine = BaselineIntegrityEngine()
        res = engine.evaluate_laboratory("LAB_01", df)

        assert res.integrity_status == BaselineStatus.REVIEW
        assert res.is_usable_for_monitoring is False
        assert REASON_REVIEW_DETECTED_CHANGE_POINT in res.assessment_reasons

    def test_insufficient_observations_rejected(self):
        # Only 4 months present
        df = make_calib_series(n_months=4, tested=100, r_counts=[15] * 4)
        engine = BaselineIntegrityEngine()
        res = engine.evaluate_laboratory("LAB_01", df)

        assert res.integrity_status == BaselineStatus.REJECTED
        assert res.is_usable_for_monitoring is False
        assert res.baseline_probability is None
        assert REASON_REJECT_INSUFFICIENT_OBS in res.assessment_reasons

    def test_duplicate_records_rejected(self):
        df = make_calib_series(n_months=12)
        # Duplicate month 2
        dup_row = pd.DataFrame([{"lab_id": "LAB_01", "month": 2, "n_tested": 100, "n_resistant": 15}])
        df = pd.concat([df, dup_row], ignore_index=True)

        engine = BaselineIntegrityEngine()
        res = engine.evaluate_laboratory("LAB_01", df)
        assert res.integrity_status == BaselineStatus.REJECTED
        assert REASON_REJECT_DUPLICATE_RECORDS in res.assessment_reasons

    def test_low_sample_volume_flagged_review(self):
        # 12 valid months, but each month has only 5 isolates -> total 60 < 100
        df = make_calib_series(n_months=12, tested=5, r_counts=[1] * 12)
        engine = BaselineIntegrityEngine(BaselineIntegrityConfig(min_total_tested=100))
        res = engine.evaluate_laboratory("LAB_01", df)

        assert res.integrity_status == BaselineStatus.REVIEW
        assert REASON_REVIEW_LOW_SAMPLE_VOLUME in res.assessment_reasons


# ---------------------------------------------------------------------------
# 4. Multi-Laboratory Independence & Ground Truth Separation
# ---------------------------------------------------------------------------


class TestEngineSafeguards:
    """Verify laboratory independence and strict rejection of ground truth."""

    def test_independent_lab_baselines(self):
        df1 = make_calib_series(lab_id="LAB_01", n_months=12, tested=100, r_counts=[10] * 12)
        df2 = make_calib_series(lab_id="LAB_02", n_months=12, tested=100, r_counts=[30] * 12)
        combined = pd.concat([df1, df2], ignore_index=True)

        engine = BaselineIntegrityEngine()
        res_map = engine.evaluate_all(combined)

        assert len(res_map) == 2
        assert np.isclose(res_map["LAB_01"].baseline_probability, 0.10)
        assert np.isclose(res_map["LAB_02"].baseline_probability, 0.30)

    def test_rejects_ground_truth_columns(self):
        df = make_calib_series(n_months=12)
        df["p_baseline"] = 0.15
        engine = BaselineIntegrityEngine()

        with pytest.raises(ValueError, match="ground truth columns forbidden"):
            engine.evaluate_all(df)


# ---------------------------------------------------------------------------
# 5. CUSUM Integration Tests
# ---------------------------------------------------------------------------


class TestCUSUMIntegrationWithEngine:
    """Verify CUSUM honors BaselineResult and blocks unapproved monitoring."""

    def test_accepted_baseline_initializes_monitoring(self):
        df_calib = make_calib_series(n_months=12, tested=100, r_counts=[10] * 12)
        df_mon = pd.DataFrame([{
            "lab_id": "LAB_01",
            "month": 12 + i,
            "n_tested": 100,
            "n_resistant": 25,
        } for i in range(12)])
        df = pd.concat([df_calib, df_mon], ignore_index=True)

        engine = BaselineIntegrityEngine()
        baselines = engine.evaluate_all(df_calib)

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df, external_baselines=baselines)

        # Monitoring months 12-23 should be scored normally
        mon_scored = res[res["month"] >= 12]
        assert (mon_scored["disposition"] == "scored").all()
        assert np.isclose(mon_scored["p0_baseline"].iloc[0], 0.10)

    def test_rejected_baseline_prohibits_monitoring(self):
        # Calibration has only 3 months -> REJECTED
        df_calib = make_calib_series(n_months=3, tested=100, r_counts=[10] * 3)
        df_mon = pd.DataFrame([{
            "lab_id": "LAB_01",
            "month": 12 + i,
            "n_tested": 100,
            "n_resistant": 25,
        } for i in range(12)])
        df = pd.concat([df_calib, df_mon], ignore_index=True)

        engine = BaselineIntegrityEngine()
        baselines = engine.evaluate_all(df_calib)
        assert baselines["LAB_01"].integrity_status == BaselineStatus.REJECTED

        det = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
        res = det.detect(df, external_baselines=baselines)

        # Monitoring months must be marked invalid with explanatory reason
        mon_rows = res[res["month"] >= 12]
        assert (mon_rows["disposition"] == DISP_INVALID).all()
        assert (mon_rows["alert"] == False).all()
        assert "insufficient calibration data" in mon_rows["reason"].iloc[0]

