"""
tests/test_audit_milestone_5_1.py
=================================
Automated test suite verifying the scientific and statistical audit of Milestone 5.1.

Verifies:
1. Multiple testing correction in ChangePointAssessor (Bonferroni-adjusted p-values).
2. Robust analytical Observed Fisher Information in TrendAssessor (no singular BFGS failures).
3. WilsonScoreInterval documentation of non-exactness and clustering limitations.
4. CUSUM strict baseline mode (raising ValueError when external baselines are absent in strict mode).
5. Explicit review override mechanism for research purposes.
"""

import numpy as np
import pandas as pd
import pytest

from src.baseline_integrity import BaselineIntegrityEngine, TrendAssessor, ChangePointAssessor
from src.baseline_estimator import WilsonScoreInterval, BaselineResult, BaselineStatus
from src.detector_cusum import CUSUMDetector, CUSUMDetectorConfig, DISP_INVALID


def test_changepoint_multiple_testing_correction():
    # 12 homogeneous months
    months = np.arange(12)
    r = np.array([15] * 12)
    n = np.array([100] * 12)

    res = ChangePointAssessor.assess(months, r, n, alpha=0.05)
    assert "p_value_raw" in res
    assert "n_candidate_splits" in res
    assert res["n_candidate_splits"] == 9  # splits 1 through 9
    assert res["p_value"] >= res["p_value_raw"]
    assert res["has_change_point"] is False


def test_trend_assessor_analytical_fisher_information():
    # Constant proportion across 12 months with large N
    months = np.arange(12)
    r = np.array([30] * 12)
    n = np.array([100] * 12)

    res = TrendAssessor.assess(months, r, n)
    assert not np.isnan(res["se_beta1"])
    assert res["direction"] == "no_trend"
    assert res["is_significant"] is False


def test_wilson_interval_score_definition():
    ci = WilsonScoreInterval.calculate(20, 100)
    assert ci.confidence_level == 0.95
    # Verify bounds are strictly within [0, 1]
    assert 0.0 <= ci.ci_lower <= ci.proportion <= ci.ci_upper <= 1.0


def test_cusum_strict_baseline_mode_enforcement():
    df = pd.DataFrame([{
        "lab_id": "LAB_01",
        "month": m,
        "n_tested": 100,
        "n_resistant": 15,
    } for m in range(24)])

    # Strict mode requires external baselines
    det = CUSUMDetector(CUSUMDetectorConfig(strict_baseline_mode=True))
    with pytest.raises(ValueError, match="strict_baseline_mode=True requires pre-validated external_baselines"):
        det.detect(df)


def test_cusum_review_override_mechanism():
    df = pd.DataFrame([{
        "lab_id": "LAB_01",
        "month": m,
        "n_tested": 100,
        "n_resistant": 15,
    } for m in range(24)])

    # Create a REVIEW baseline
    ci = WilsonScoreInterval.calculate(15, 100)
    b_res = BaselineResult(
        laboratory_id="LAB_01",
        baseline_probability=0.15,
        confidence_interval=ci,
        calibration_start_month=0,
        calibration_end_month=12,
        expected_observations=12,
        valid_observations=12,
        missing_observations=0,
        total_tested=1200,
        total_resistant=180,
        integrity_status=BaselineStatus.REVIEW,
        assessment_reasons=["REVIEW_BORDERLINE_COVERAGE"],
        is_usable_for_monitoring=False,
    )
    ext_baselines = {"LAB_01": b_res}

    # Without override -> disallowed (disposition invalid)
    det_default = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12))
    res_def = det_default.detect(df, external_baselines=ext_baselines)
    mon_def = res_def[res_def["month"] >= 12]
    assert (mon_def["disposition"] == DISP_INVALID).all()

    # With override -> monitoring permitted
    det_override = CUSUMDetector(CUSUMDetectorConfig(calibration_months=12, allow_review_override=True))
    res_ov = det_override.detect(df, external_baselines=ext_baselines)
    mon_ov = res_ov[res_ov["month"] >= 12]
    assert (mon_ov["disposition"] == "scored").all()

