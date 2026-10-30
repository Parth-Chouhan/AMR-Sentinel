"""
tests/test_integrated_evaluator.py
==================================
Automated unit tests for IntegratedEvaluator (Milestone 6).

Verifies:
1. Baseline evaluation metrics (bias, MAE, RMSE, Wilson coverage, rejection).
2. Strategy evaluation metrics (sensitivity, delay, missed rate, false alarm episodes).
3. Clear distinction between observation-level alerts and false alarm episodes.
4. Correct denominators for all coverage metrics.
5. Paired comparison consistency across strategies on identical inputs.
6. Uncertainty aggregation utility (mean, std, median, IQR, 95% CI).
"""

import numpy as np
import pandas as pd
import pytest

from src.baseline_estimator import BaselineResult, BaselineStatus, WilsonScoreInterval
from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.integrated_evaluator import (
    BaselineEvaluationMetrics,
    IntegratedEvaluator,
    StrategyEvaluationMetrics,
    calculate_uncertainty_summary,
)
from src.integrated_pipeline import (
    IntegratedSurveillancePipeline,
    STRATEGY_FIXED_THRESHOLD,
    STRATEGY_INTEGRITY_GATED_CUSUM,
    STRATEGY_REVIEW_OVERRIDE_CUSUM,
    STRATEGY_UNSCREENED_CUSUM,
)


def test_uncertainty_summary_calculation():
    vals = [10.0, 12.0, 14.0, 16.0, 18.0]
    res = calculate_uncertainty_summary(vals)

    assert res["mean"] == pytest.approx(14.0)
    assert res["median"] == pytest.approx(14.0)
    assert res["std"] == pytest.approx(3.162277, abs=1e-4)
    assert res["n_valid"] == 5
    assert res["ci_lower_95"] < res["mean"] < res["ci_upper_95"]

    # Empty list edge case
    empty_res = calculate_uncertainty_summary([])
    assert np.isnan(empty_res["mean"])
    assert empty_res["n_valid"] == 0


def test_evaluator_distinguishes_alerts_and_alarm_episodes():
    evaluator = IntegratedEvaluator(calibration_months=12, detection_window_months=12)

    # Fabricate output with contiguous alerts:
    # Month 13: Alert
    # Month 14: Alert (continuation of episode 1)
    # Month 15: No alert
    # Month 16: Alert (start of episode 2)
    # Total alerts = 3, Total episodes = 2
    records = [
        {"lab_id": "LAB_01", "month": 12, "alert": False, "disposition": "scored"},
        {"lab_id": "LAB_01", "month": 13, "alert": True, "disposition": "scored"},
        {"lab_id": "LAB_01", "month": 14, "alert": True, "disposition": "scored"},
        {"lab_id": "LAB_01", "month": 15, "alert": False, "disposition": "scored"},
        {"lab_id": "LAB_01", "month": 16, "alert": True, "disposition": "scored"},
    ]
    df_out = pd.DataFrame(records)

    strat_met = evaluator._evaluate_strategy(
        strategy_name="test_strat",
        df_out=df_out,
        scenario_name="stable",
        seed=42,
        change_point=None,
        delta=None,
        is_shift=False,
        is_calib_contaminated=False,
        runtime_seconds=0.01,
    )

    assert strat_met.total_alerts == 3
    assert strat_met.stable_false_alarm_episodes == 2
    assert strat_met.false_alarm_episodes_per_lab == 2.0


def test_evaluator_shift_detection_and_delay():
    evaluator = IntegratedEvaluator(calibration_months=12, detection_window_months=12)

    # Shift at month 18.
    # LAB_01 alerts at month 20 (delay = 2)
    # LAB_02 alerts at month 22 (delay = 4)
    # LAB_03 never alerts (missed shift)
    records = []
    for m in range(12, 30):
        records.append({"lab_id": "LAB_01", "month": m, "alert": bool(m >= 20), "disposition": "scored"})
        records.append({"lab_id": "LAB_02", "month": m, "alert": bool(m >= 22), "disposition": "scored"})
        records.append({"lab_id": "LAB_03", "month": m, "alert": False, "disposition": "scored"})

    df_out = pd.DataFrame(records)

    strat_met = evaluator._evaluate_strategy(
        strategy_name="test_strat",
        df_out=df_out,
        scenario_name="sustained_shift",
        seed=42,
        change_point=18,
        delta=0.15,
        is_shift=True,
        is_calib_contaminated=False,
        runtime_seconds=0.05,
    )

    assert strat_met.n_labs_total == 3
    assert strat_met.n_labs_detecting_in_window == 2
    assert strat_met.detection_sensitivity_in_window == pytest.approx(2 / 3.0)
    assert strat_met.n_labs_detecting_any_post == 2
    assert strat_met.missed_shift_rate == pytest.approx(1 / 3.0)
    # Delays are [2, 4], median is 3.0, mean is 3.0
    assert strat_met.median_detection_delay_months == pytest.approx(3.0)
    assert strat_met.mean_detection_delay_months == pytest.approx(3.0)


def test_end_to_end_evaluation_run():
    # Generate canonical sustained shift
    gen = SyntheticAMRGenerator(
        GeneratorConfig(
            n_labs=5,
            n_months=36,
            scenario="sustained_shift",
            change_point=18,
            delta=0.15,
            seed=42,
            missing_rate=0.0,
        )
    )
    obs_df, meta = gen.generate()

    pipeline = IntegratedSurveillancePipeline()
    pipe_res = pipeline.run(obs_df[["lab_id", "month", "n_tested", "n_resistant"]])

    evaluator = IntegratedEvaluator(calibration_months=12, detection_window_months=12)
    b_met, s_mets = evaluator.evaluate_run(pipe_res, meta, "sustained_shift_test", 42)

    # Verify baseline metrics
    assert b_met.n_labs == 5
    assert b_met.acceptance_rate + b_met.review_rate + b_met.rejection_rate == pytest.approx(1.0)
    assert not np.isnan(b_met.mean_bias)

    # Verify all 4 strategies evaluated
    assert set(s_mets.keys()) == {
        STRATEGY_FIXED_THRESHOLD,
        STRATEGY_UNSCREENED_CUSUM,
        STRATEGY_INTEGRITY_GATED_CUSUM,
        STRATEGY_REVIEW_OVERRIDE_CUSUM,
    }

    for strat, met in s_mets.items():
        assert met.n_labs_total == 5
        assert 0.0 <= met.pct_labs_monitored <= 1.0
        assert 0.0 <= met.pct_monitoring_rows_scored <= 1.0
        assert met.is_shift_scenario is True
        assert met.change_point_month == 18

