"""
tests/test_baseline_estimator.py
================================
Unit tests for baseline estimation and Wilson score intervals.

Covers:
- Wilson score interval exact calculations
- Degenerate/edge case proportions (0, 1, 0 denominators)
- Structured BaselineResult attributes and serialisation
- Clamping and precision
"""

import math
import numpy as np
import pytest

from src.baseline_estimator import (
    BaselineResult,
    BaselineStatus,
    WilsonScoreInterval,
)


class TestWilsonScoreInterval:
    """Verify Wilson score confidence interval correctness."""

    def test_hand_calculated_interval(self):
        # 20 resistant out of 100 tested -> p_hat = 0.20
        # Wilson 95% interval for 20/100: [0.1334, 0.2888]
        ci = WilsonScoreInterval.calculate(total_resistant=20, total_tested=100, confidence_level=0.95)
        assert np.isclose(ci.proportion, 0.20)
        assert 0.13 <= ci.ci_lower <= 0.14
        assert 0.28 <= ci.ci_upper <= 0.29
        assert ci.ci_lower < ci.proportion < ci.ci_upper

    def test_zero_resistant_interval(self):
        # 0 resistant out of 100 tested -> lower bound must be exactly 0.0
        ci = WilsonScoreInterval.calculate(total_resistant=0, total_tested=100)
        assert ci.proportion == 0.0
        assert ci.ci_lower == 0.0
        assert 0.03 <= ci.ci_upper <= 0.04  # Rule of three approx

    def test_all_resistant_interval(self):
        # 100 resistant out of 100 tested -> upper bound must be exactly 1.0
        ci = WilsonScoreInterval.calculate(total_resistant=100, total_tested=100)
        assert ci.proportion == 1.0
        assert ci.ci_upper == 1.0
        assert 0.96 <= ci.ci_lower <= 0.97

    def test_zero_tested_denominator(self):
        ci = WilsonScoreInterval.calculate(total_resistant=0, total_tested=0)
        assert np.isnan(ci.proportion)
        assert np.isnan(ci.ci_lower)
        assert np.isnan(ci.ci_upper)


class TestBaselineResultStructure:
    """Verify BaselineResult serialisation and attributes."""

    def test_result_to_dict_conversion(self):
        ci = WilsonScoreInterval.calculate(20, 100)
        res = BaselineResult(
            laboratory_id="LAB_01",
            baseline_probability=0.20,
            confidence_interval=ci,
            calibration_start_month=0,
            calibration_end_month=12,
            expected_observations=12,
            valid_observations=12,
            missing_observations=0,
            total_tested=100,
            total_resistant=20,
            integrity_status=BaselineStatus.ACCEPTED,
            assessment_reasons=["ACCEPT_CLEAN_STABLE"],
            explanation="Clean baseline",
            is_usable_for_monitoring=True,
        )
        d = res.to_dict()
        assert d["laboratory_id"] == "LAB_01"
        assert d["integrity_status"] == "ACCEPTED"
        assert d["coverage_pct"] == 100.0
        assert d["is_usable_for_monitoring"] is True

