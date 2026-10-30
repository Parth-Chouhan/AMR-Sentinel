"""
tests/test_generator.py
=======================
Automated test suite for the AMR Sentinel synthetic data generator.

Run:
    pytest tests/ -v

ALL DATA IN THESE TESTS IS ENTIRELY SYNTHETIC.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# Ensure project root is on path regardless of where pytest is invoked
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator import GeneratorConfig, SyntheticAMRGenerator, save_dataset
from src.validator import DataValidator

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

REQUIRED_OBS_COLUMNS = {"lab_id", "month", "n_tested", "n_resistant", "scenario"}


def make_stable(seed: int = 0, missing_rate: float = 0.0, **kwargs) -> tuple:
    cfg = GeneratorConfig(
        n_labs=5,
        n_months=12,
        scenario="stable",
        seed=seed,
        missing_rate=missing_rate,
        **kwargs,
    )
    gen = SyntheticAMRGenerator(cfg)
    return gen.generate()


def make_shift(
    seed: int = 0,
    change_point: int = 6,
    delta: float = 0.15,
    missing_rate: float = 0.0,
    **kwargs,
) -> tuple:
    cfg = GeneratorConfig(
        n_labs=5,
        n_months=12,
        scenario="sustained_shift",
        seed=seed,
        change_point=change_point,
        delta=delta,
        missing_rate=missing_rate,
        **kwargs,
    )
    gen = SyntheticAMRGenerator(cfg)
    return gen.generate()


# ---------------------------------------------------------------------------
# Test 1 — Reproducibility
# ---------------------------------------------------------------------------

class TestReproducibility:
    """Same seed must produce byte-identical output."""

    def test_stable_reproducibility(self):
        obs1, meta1 = make_stable(seed=99)
        obs2, meta2 = make_stable(seed=99)
        pd.testing.assert_frame_equal(obs1, obs2)
        assert meta1["ground_truth"]["p_baseline_per_lab"] == \
               meta2["ground_truth"]["p_baseline_per_lab"]

    def test_shift_reproducibility(self):
        obs1, _ = make_shift(seed=77)
        obs2, _ = make_shift(seed=77)
        pd.testing.assert_frame_equal(obs1, obs2)

    def test_different_seeds_differ(self):
        obs1, _ = make_stable(seed=1)
        obs2, _ = make_stable(seed=2)
        # With high probability counts will differ; check sum differs
        assert obs1["n_tested"].sum() != obs2["n_tested"].sum() or \
               obs1["n_resistant"].sum() != obs2["n_resistant"].sum(), \
               "Two different seeds produced identical n_tested AND n_resistant sums"


# ---------------------------------------------------------------------------
# Test 2 — Schema
# ---------------------------------------------------------------------------

class TestSchema:
    """Observations must have the correct columns and dtypes."""

    def test_required_columns_present(self):
        obs, _ = make_stable()
        assert REQUIRED_OBS_COLUMNS.issubset(set(obs.columns)), \
            f"Missing columns: {REQUIRED_OBS_COLUMNS - set(obs.columns)}"

    def test_no_ground_truth_columns_in_observations(self):
        """Ground-truth data must not bleed into observations."""
        obs, _ = make_shift()
        forbidden = {"p_baseline", "delta", "change_point", "ground_truth"}
        leaked = forbidden.intersection(set(obs.columns))
        assert not leaked, f"Ground-truth columns found in observations: {leaked}"

    def test_lab_id_is_string(self):
        obs, _ = make_stable()
        # Accept both legacy object dtype and modern pandas StringDtype
        # (pandas >= 2.0 on Python 3.14 may infer StringDtype instead of object)
        assert pd.api.types.is_string_dtype(obs["lab_id"]), \
            f"lab_id should be a string dtype, got {obs['lab_id'].dtype}"

    def test_month_is_integer(self):
        obs, _ = make_stable()
        assert pd.api.types.is_integer_dtype(obs["month"]), \
            f"month dtype should be integer, got {obs['month'].dtype}"

    def test_scenario_column_values(self):
        obs, _ = make_stable()
        assert (obs["scenario"] == "stable").all()
        obs2, _ = make_shift()
        assert (obs2["scenario"] == "sustained_shift").all()

    def test_row_count(self):
        obs, _ = make_stable()
        assert len(obs) == 5 * 12  # n_labs * n_months

    def test_lab_ids(self):
        obs, _ = make_stable()
        expected_labs = {f"LAB_{i:02d}" for i in range(1, 6)}
        assert set(obs["lab_id"].unique()) == expected_labs


# ---------------------------------------------------------------------------
# Test 3 — Count ranges
# ---------------------------------------------------------------------------

class TestCountRanges:
    """n_resistant <= n_tested, both non-negative, for all non-missing rows."""

    def test_resistant_lte_tested(self):
        obs, _ = make_stable()
        valid = obs.dropna(subset=["n_tested", "n_resistant"])
        n_tested = valid["n_tested"].astype(int)
        n_resistant = valid["n_resistant"].astype(int)
        bad = (n_resistant > n_tested).sum()
        assert bad == 0, f"{bad} rows have n_resistant > n_tested"

    def test_tested_positive(self):
        obs, _ = make_stable()
        valid = obs.dropna(subset=["n_tested"])
        bad = (valid["n_tested"].astype(int) < 1).sum()
        assert bad == 0, f"{bad} rows have n_tested < 1"

    def test_resistant_non_negative(self):
        obs, _ = make_stable()
        valid = obs.dropna(subset=["n_resistant"])
        bad = (valid["n_resistant"].astype(int) < 0).sum()
        assert bad == 0, f"{bad} rows have n_resistant < 0"

    def test_with_sustained_shift(self):
        """Count constraints also hold post-shift."""
        obs, _ = make_shift(delta=0.30)
        valid = obs.dropna(subset=["n_tested", "n_resistant"])
        n_tested = valid["n_tested"].astype(int)
        n_resistant = valid["n_resistant"].astype(int)
        assert (n_resistant <= n_tested).all()
        assert (n_tested >= 1).all()
        assert (n_resistant >= 0).all()


# ---------------------------------------------------------------------------
# Test 4 — Change-point metadata
# ---------------------------------------------------------------------------

class TestChangePointMetadata:
    """Metadata must carry ground-truth change-point info; observations must not."""

    def test_metadata_contains_change_point(self):
        _, meta = make_shift(change_point=6)
        assert meta["ground_truth"]["change_point_month"] == 6

    def test_metadata_contains_delta(self):
        _, meta = make_shift(delta=0.20)
        assert meta["ground_truth"]["delta"] == pytest.approx(0.20)

    def test_metadata_contains_p_baseline(self):
        _, meta = make_shift()
        p_dict = meta["ground_truth"]["p_baseline_per_lab"]
        assert len(p_dict) == 5
        for val in p_dict.values():
            assert 0.0 <= val <= 1.0, f"Baseline p out of range: {val}"

    def test_metadata_has_synthetic_notice(self):
        _, meta = make_stable()
        assert "synthetic" in meta["synthetic_data_notice"].lower()

    def test_stable_change_point_is_none(self):
        _, meta = make_stable()
        assert meta["ground_truth"]["change_point_month"] is None

    def test_stable_delta_is_zero(self):
        _, meta = make_stable()
        assert meta["ground_truth"]["delta"] == 0.0

    def test_metadata_keys_match_scenario(self):
        _, meta_shift = make_shift()
        assert meta_shift["scenario"] == "sustained_shift"
        _, meta_stable = make_stable()
        assert meta_stable["scenario"] == "stable"


# ---------------------------------------------------------------------------
# Test 5 — Missing rate
# ---------------------------------------------------------------------------

class TestMissingRate:
    """Observed missing fraction should be approximately equal to configured rate."""

    @pytest.mark.parametrize("rate", [0.05, 0.10, 0.20])
    def test_missing_rate_approximate(self, rate):
        # Use large dataset for stable estimates (10 labs × 36 months = 360 rows)
        cfg = GeneratorConfig(
            n_labs=10,
            n_months=36,
            scenario="stable",
            seed=123,
            missing_rate=rate,
        )
        gen = SyntheticAMRGenerator(cfg)
        obs, _ = gen.generate()
        observed_rate = obs["n_tested"].isna().mean()
        # Allow ±7% absolute deviation (stochastic, finite sample)
        assert abs(observed_rate - rate) < 0.07, (
            f"Missing rate {observed_rate:.3f} too far from {rate:.3f}"
        )

    def test_zero_missing_rate_no_nans(self):
        obs, _ = make_stable(missing_rate=0.0)
        assert obs["n_tested"].isna().sum() == 0
        assert obs["n_resistant"].isna().sum() == 0

    def test_missing_both_columns_together(self):
        """When a row is missing, both n_tested and n_resistant must be NaN."""
        obs, _ = make_stable(missing_rate=0.15, seed=7)
        tested_missing = obs["n_tested"].isna()
        resistant_missing = obs["n_resistant"].isna()
        assert (tested_missing == resistant_missing).all(), (
            "n_tested and n_resistant missingness is not aligned"
        )


# ---------------------------------------------------------------------------
# Test 6 — Invalid parameters
# ---------------------------------------------------------------------------

class TestInvalidParams:
    """Generator must raise ValueError for invalid configurations."""

    def test_invalid_scenario(self):
        with pytest.raises(ValueError, match="scenario"):
            GeneratorConfig(scenario="unknown").validate()

    def test_n_labs_zero(self):
        with pytest.raises(ValueError, match="n_labs"):
            GeneratorConfig(n_labs=0).validate()

    def test_n_months_one(self):
        with pytest.raises(ValueError, match="n_months"):
            GeneratorConfig(n_months=1).validate()

    def test_negative_alpha(self):
        with pytest.raises(ValueError, match="alpha_shape"):
            GeneratorConfig(alpha_shape=0.0).validate()

    def test_negative_beta(self):
        with pytest.raises(ValueError, match="beta_shape"):
            GeneratorConfig(beta_shape=-1.0).validate()

    def test_zero_vol_mean(self):
        with pytest.raises(ValueError, match="vol_mean"):
            GeneratorConfig(vol_mean=0.0).validate()

    def test_missing_rate_one(self):
        with pytest.raises(ValueError, match="missing_rate"):
            GeneratorConfig(missing_rate=1.0).validate()

    def test_missing_rate_negative(self):
        with pytest.raises(ValueError, match="missing_rate"):
            GeneratorConfig(missing_rate=-0.1).validate()

    def test_shift_missing_change_point(self):
        with pytest.raises(ValueError, match="change_point"):
            GeneratorConfig(scenario="sustained_shift").validate()

    def test_shift_change_point_out_of_range(self):
        with pytest.raises(ValueError, match="change_point"):
            GeneratorConfig(
                scenario="sustained_shift",
                n_months=12,
                change_point=12,  # must be < n_months
            ).validate()

    def test_shift_change_point_zero(self):
        with pytest.raises(ValueError, match="change_point"):
            GeneratorConfig(
                scenario="sustained_shift",
                n_months=12,
                change_point=0,  # must be >= 1
            ).validate()

    def test_shift_delta_zero(self):
        with pytest.raises(ValueError, match="delta"):
            GeneratorConfig(
                scenario="sustained_shift",
                n_months=12,
                change_point=6,
                delta=0.0,
            ).validate()


# ---------------------------------------------------------------------------
# Test 7 — Stable scenario
# ---------------------------------------------------------------------------

class TestStableScenario:
    """Stable scenario: delta = 0, validation passes, correct row structure."""

    def test_stable_metadata_delta_zero(self):
        _, meta = make_stable()
        assert meta["ground_truth"]["delta"] == 0.0

    def test_stable_metadata_change_point_none(self):
        _, meta = make_stable()
        assert meta["ground_truth"]["change_point_month"] is None

    def test_stable_passes_validator(self):
        obs, _ = make_stable()
        result = DataValidator().validate(obs)
        assert result.passed, str(result)

    def test_stable_all_months_present(self):
        obs, _ = make_stable()
        assert set(obs["month"].unique()) == set(range(12))


# ---------------------------------------------------------------------------
# Test 8 — Sustained shift
# ---------------------------------------------------------------------------

class TestSustainedShift:
    """Sustained-shift scenario: metadata records correct parameters."""

    def test_shift_metadata_delta_positive(self):
        _, meta = make_shift(delta=0.20)
        assert meta["ground_truth"]["delta"] > 0

    def test_shift_metadata_change_point_recorded(self):
        _, meta = make_shift(change_point=8)
        assert meta["ground_truth"]["change_point_month"] == 8

    def test_shift_passes_validator(self):
        obs, _ = make_shift()
        result = DataValidator().validate(obs)
        assert result.passed, str(result)

    def test_shift_clamps_p_at_one(self):
        """Resistance proportion must never exceed 1.0 even with large delta."""
        # High baseline + large delta should still be clamped
        cfg = GeneratorConfig(
            n_labs=10,
            n_months=24,
            scenario="sustained_shift",
            seed=0,
            alpha_shape=8.0,   # high baseline p
            beta_shape=2.0,
            change_point=12,
            delta=0.99,         # huge shift
            missing_rate=0.0,
        )
        gen = SyntheticAMRGenerator(cfg)
        obs, _ = gen.generate()
        # If p were > 1 the binomial draw would have errored; just verify counts
        valid = obs.dropna(subset=["n_tested", "n_resistant"])
        assert (valid["n_resistant"].astype(int) <= valid["n_tested"].astype(int)).all()

    def test_shift_observable_in_resistant_counts(self):
        """
        Post-shift resistant counts should be higher on average than pre-shift.
        Uses a large sample to reduce flakiness.
        """
        cfg = GeneratorConfig(
            n_labs=20,
            n_months=40,
            scenario="sustained_shift",
            seed=42,
            alpha_shape=2.0,
            beta_shape=8.0,
            vol_mean=500.0,   # large volumes for stable estimates
            change_point=20,
            delta=0.20,
            missing_rate=0.0,
        )
        gen = SyntheticAMRGenerator(cfg)
        obs, meta = gen.generate()

        cp = meta["ground_truth"]["change_point_month"]
        pre = obs[obs["month"] < cp]
        post = obs[obs["month"] >= cp]

        pre_rate = (pre["n_resistant"].astype(int) / pre["n_tested"].astype(int)).mean()
        post_rate = (post["n_resistant"].astype(int) / post["n_tested"].astype(int)).mean()

        assert post_rate > pre_rate, (
            f"Expected post-shift rate ({post_rate:.4f}) > "
            f"pre-shift rate ({pre_rate:.4f})"
        )


# ---------------------------------------------------------------------------
# Test: Validator detects data corruption
# ---------------------------------------------------------------------------

class TestValidatorDetectsCorruption:
    """Ensure DataValidator catches injected errors."""

    def test_missing_column_fails(self):
        obs, _ = make_stable()
        obs = obs.drop(columns=["n_tested"])
        result = DataValidator().validate(obs)
        assert not result.passed
        assert any("n_tested" in e for e in result.errors)

    def test_impossible_count_fails(self):
        obs, _ = make_stable()
        # Inject an impossible value: n_resistant > n_tested
        obs = obs.copy()
        obs.loc[0, "n_resistant"] = obs.loc[0, "n_tested"] + 100
        result = DataValidator().validate(obs)
        assert not result.passed

    def test_duplicate_fails(self):
        obs, _ = make_stable()
        obs_duped = pd.concat([obs, obs.iloc[:1]], ignore_index=True)
        result = DataValidator().validate(obs_duped)
        assert not result.passed

    def test_clean_data_passes(self):
        obs, _ = make_stable()
        result = DataValidator().validate(obs)
        assert result.passed, str(result)
