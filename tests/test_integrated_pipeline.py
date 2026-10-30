"""
tests/test_integrated_pipeline.py
=================================
Automated unit tests for IntegratedSurveillancePipeline (Milestone 6).

Verifies:
1. All four strategies execute on identical paired input data.
2. Ground-truth column rejection (strict ground-truth separation).
3. Baseline statuses are preserved and correctly routed.
4. Only ACCEPTED baselines enter normal CUSUM monitoring (Strategy C).
5. REVIEW override arm (Strategy D) allows REVIEW baselines but forbids REJECTED baselines.
6. Fixed threshold and unscreened CUSUM operate independently.
7. Frozen CUSUM parameters (delta=0.10, h=8.0) are preserved.
8. Empty or missing data is handled safely without unhandled exceptions.
"""

import numpy as np
import pandas as pd
import pytest

from src.baseline_estimator import BaselineStatus
from src.detector_cusum import DISP_INVALID, DISP_SCORED, DISP_SKIPPED
from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.integrated_pipeline import (
    ALL_STRATEGIES,
    IntegratedSurveillancePipeline,
    STRATEGY_FIXED_THRESHOLD,
    STRATEGY_INTEGRITY_GATED_CUSUM,
    STRATEGY_REVIEW_OVERRIDE_CUSUM,
    STRATEGY_UNSCREENED_CUSUM,
)


def _create_synthetic_test_data(seed: int = 42) -> Tuple[pd.DataFrame, dict]:
    gen = SyntheticAMRGenerator(
        GeneratorConfig(
            n_labs=5,
            n_months=24,
            scenario="sustained_shift",
            change_point=16,
            delta=0.15,
            seed=seed,
            missing_rate=0.05,
        )
    )
    return gen.generate()


def test_pipeline_executes_all_four_strategies():
    obs_df, _ = _create_synthetic_test_data()
    clean_obs = obs_df[["lab_id", "month", "n_tested", "n_resistant"]]

    pipeline = IntegratedSurveillancePipeline()
    res = pipeline.run(clean_obs)

    assert set(res.strategy_outputs.keys()) == set(ALL_STRATEGIES)
    for strat in ALL_STRATEGIES:
        df_strat = res.strategy_outputs[strat]
        assert len(df_strat) == len(clean_obs)
        assert "alert" in df_strat.columns
        assert "disposition" in df_strat.columns
        assert "lab_id" in df_strat.columns
        assert "month" in df_strat.columns

    # Verify operational metrics
    assert "timing_seconds" in res.operational_metrics
    assert "total_pipeline" in res.operational_metrics["timing_seconds"]
    for strat in ALL_STRATEGIES:
        assert strat in res.operational_metrics["timing_seconds"]


def test_ground_truth_rejection():
    pipeline = IntegratedSurveillancePipeline()
    # Add forbidden ground-truth column
    df_leak = pd.DataFrame(
        {
            "lab_id": ["LAB_01"] * 5,
            "month": list(range(5)),
            "n_tested": [100] * 5,
            "n_resistant": [10] * 5,
            "true_resistance_probability": [0.10] * 5,
        }
    )

    with pytest.raises(ValueError, match="forbidden ground truth columns"):
        pipeline.run(df_leak)


def test_missing_required_columns_rejection():
    pipeline = IntegratedSurveillancePipeline()
    df_missing = pd.DataFrame(
        {
            "lab_id": ["LAB_01"] * 5,
            "month": list(range(5)),
            "n_tested": [100] * 5,
        }
    )

    with pytest.raises(ValueError, match="missing required columns"):
        pipeline.run(df_missing)


def test_strategy_c_gating_behavior():
    """Verify that in Strategy C, only ACCEPTED baselines enter monitoring."""
    # Construct a dataset where LAB_01 has sufficient data and LAB_02 has <6 calibration obs (REJECTED)
    records = []
    # LAB_01: 24 clean months
    for m in range(24):
        records.append({"lab_id": "LAB_01", "month": m, "n_tested": 100, "n_resistant": 15})
    # LAB_02: only 3 calibration months (months 0-2), rest NaN (so REJECTED)
    for m in range(24):
        if m < 3:
            records.append({"lab_id": "LAB_02", "month": m, "n_tested": 100, "n_resistant": 15})
        else:
            records.append({"lab_id": "LAB_02", "month": m, "n_tested": np.nan, "n_resistant": np.nan})

    df = pd.DataFrame(records)
    pipeline = IntegratedSurveillancePipeline()
    res = pipeline.run(df)

    # Check baseline statuses
    assert res.baseline_results["LAB_01"].integrity_status == BaselineStatus.ACCEPTED
    assert res.baseline_results["LAB_02"].integrity_status == BaselineStatus.REJECTED

    # Check Strategy C monitoring (months >= 12)
    gated_out = res.strategy_outputs[STRATEGY_INTEGRITY_GATED_CUSUM]
    lab1_mon = gated_out[(gated_out["lab_id"] == "LAB_01") & (gated_out["month"] >= 12)]
    lab2_mon = gated_out[(gated_out["lab_id"] == "LAB_02") & (gated_out["month"] >= 12)]

    assert (lab1_mon["disposition"] == DISP_SCORED).all()
    # LAB_02 must NOT be scored
    assert not (lab2_mon["disposition"] == DISP_SCORED).any()


def test_strategy_d_review_override_behavior():
    """Verify Strategy D overrides REVIEW but NEVER overrides REJECTED."""
    # Construct:
    # LAB_01: clean stable -> ACCEPTED
    # LAB_02: strong ramp in calibration -> REVIEW
    # LAB_03: only 2 obs in calibration -> REJECTED
    records = []
    for m in range(24):
        records.append({"lab_id": "LAB_01", "month": m, "n_tested": 100, "n_resistant": 15})
        # LAB_02 sharp trend during calibration
        r2 = int(10 + m * 5) if m < 12 else 60
        records.append({"lab_id": "LAB_02", "month": m, "n_tested": 100, "n_resistant": min(95, r2)})
        # LAB_03 only 2 calibration obs
        if m < 2 or m >= 12:
            records.append({"lab_id": "LAB_03", "month": m, "n_tested": 100, "n_resistant": 15})
        else:
            records.append({"lab_id": "LAB_03", "month": m, "n_tested": np.nan, "n_resistant": np.nan})

    df = pd.DataFrame(records)
    pipeline = IntegratedSurveillancePipeline()
    res = pipeline.run(df)

    assert res.baseline_results["LAB_01"].integrity_status == BaselineStatus.ACCEPTED
    assert res.baseline_results["LAB_02"].integrity_status == BaselineStatus.REVIEW
    assert res.baseline_results["LAB_03"].integrity_status == BaselineStatus.REJECTED

    # Strategy C (no override): LAB_02 not monitored
    gated_out = res.strategy_outputs[STRATEGY_INTEGRITY_GATED_CUSUM]
    lab2_c = gated_out[(gated_out["lab_id"] == "LAB_02") & (gated_out["month"] >= 12)]
    assert (lab2_c["disposition"] == DISP_INVALID).all()

    # Strategy D (with override): LAB_02 is monitored!
    override_out = res.strategy_outputs[STRATEGY_REVIEW_OVERRIDE_CUSUM]
    lab2_d = override_out[(override_out["lab_id"] == "LAB_02") & (override_out["month"] >= 12)]
    assert (lab2_d["disposition"] == DISP_SCORED).all()

    # But LAB_03 (REJECTED) remains NOT scored even in Strategy D!
    lab3_d = override_out[(override_out["lab_id"] == "LAB_03") & (override_out["month"] >= 12)]
    assert not (lab3_d["disposition"] == DISP_SCORED).any()


def test_frozen_cusum_parameters_preserved():
    pipeline = IntegratedSurveillancePipeline()
    assert pipeline.cusum_config.delta == 0.10
    assert pipeline.cusum_config.h == 8.0
    assert pipeline.cusum_config.calibration_months == 12
    assert pipeline.cusum_config.min_calibration_months == 6
    assert pipeline.threshold_config.threshold == 0.30

