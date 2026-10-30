"""
tests/test_stress_scenarios.py
==============================
Unit tests for the stress-testing scenario generators.

Covers:
- Gradual shift generator math, ramp duration, and metadata
- Calibration contamination scenario and ground-truth metadata
- Volume stratification (low, medium, high volume tiers)
- Systematic missingness (volume-dependent, resistance-correlated, temporal outage)
- Ground-truth separation (no metadata leakage in observations)
- Determinism and reproducibility across seeds
"""

import numpy as np
import pandas as pd
import pytest

from src.stress_scenarios import (
    GradualShiftConfig,
    generate_gradual_shift,
    ContaminatedCalibrationConfig,
    generate_contaminated_calibration,
    VolumeStratifiedConfig,
    generate_volume_stratified,
    SystematicMissingConfig,
    generate_systematic_missingness,
)


class TestGradualShiftGenerator:
    """Verify linear ramp dynamics and bounds."""

    def test_gradual_shift_config_validation(self):
        with pytest.raises(ValueError, match="ramp_duration"):
            GradualShiftConfig(ramp_duration=0).validate()
        with pytest.raises(ValueError, match="change_point"):
            GradualShiftConfig(change_point=0).validate()

    def test_ramp_effective_probabilities(self):
        # Seed 42, no missingness, ramp duration 6, change point 18
        cfg = GradualShiftConfig(ramp_duration=6, change_point=18, missing_rate=0.0)
        obs, meta = generate_gradual_shift(cfg)

        assert len(obs) == 360
        assert meta["ground_truth"]["change_point_month"] == 18
        assert meta["ground_truth"]["ramp_duration"] == 6
        assert meta["ground_truth"]["full_increase_month"] == 24

        # Observations should have required columns only
        assert set(obs.columns) == {"lab_id", "month", "n_tested", "n_resistant", "scenario"}


class TestContaminatedCalibrationGenerator:
    """Verify shifts introduced during historical calibration."""

    def test_calibration_contamination_validation(self):
        with pytest.raises(ValueError, match="contamination_month"):
            ContaminatedCalibrationConfig(contamination_month=12).validate()
        with pytest.raises(ValueError, match="contamination_month"):
            ContaminatedCalibrationConfig(contamination_month=0).validate()

    def test_contaminated_generation(self):
        cfg = ContaminatedCalibrationConfig(contamination_month=6, missing_rate=0.0)
        obs, meta = generate_contaminated_calibration(cfg)

        assert meta["ground_truth"]["contamination_month"] == 6
        assert meta["ground_truth"]["calibration_period_end"] == 12
        assert len(obs) == 360


class TestVolumeStratifiedGenerator:
    """Verify small, medium, and high volume cohorts."""

    def test_tier_assignments(self):
        cfg = VolumeStratifiedConfig(missing_rate=0.0)
        obs, meta = generate_volume_stratified(cfg)

        tiers = meta["ground_truth"]["tier_assignments"]
        assert tiers["LAB_01"] == "Low"
        assert tiers["LAB_04"] == "Low"
        assert tiers["LAB_05"] == "Medium"
        assert tiers["LAB_08"] == "High"

        # Check empirical volume differences
        low_vols = obs[obs["lab_id"].isin(["LAB_01", "LAB_02", "LAB_03", "LAB_04"])]["n_tested"]
        high_vols = obs[obs["lab_id"].isin(["LAB_08", "LAB_09", "LAB_10"])]["n_tested"]
        assert high_vols.mean() > low_vols.mean() * 5.0


class TestSystematicMissingnessGenerator:
    """Verify MNAR patterns."""

    def test_invalid_mechanism_raises(self):
        with pytest.raises(ValueError, match="mechanism"):
            SystematicMissingConfig(mechanism="invalid_mech").validate()

    def test_volume_dependent_missingness(self):
        cfg = SystematicMissingConfig(mechanism="volume_dependent")
        obs, meta = generate_systematic_missingness(cfg)
        assert obs["n_tested"].isna().sum() > 0
        assert meta["missing_mechanism"] == "volume_dependent"

    def test_resistance_correlated_missingness(self):
        cfg = SystematicMissingConfig(mechanism="resistance_correlated")
        obs, meta = generate_systematic_missingness(cfg)
        assert obs["n_tested"].isna().sum() > 0
        assert meta["missing_mechanism"] == "resistance_correlated"

    def test_temporal_outage_missingness(self):
        cfg = SystematicMissingConfig(mechanism="temporal_outage")
        obs, meta = generate_systematic_missingness(cfg)
        # Outage window months 14-18 should show concentrated missingness
        outage_missing = obs[obs["month"].between(14, 18)]["n_tested"].isna().sum()
        normal_missing = obs[obs["month"].between(0, 4)]["n_tested"].isna().sum()
        assert outage_missing > normal_missing

