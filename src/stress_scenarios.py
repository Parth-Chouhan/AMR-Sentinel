"""
src/stress_scenarios.py
=======================
Synthetic AMR surveillance generators for robustness and stress testing.

ALL DATA PRODUCED BY THIS MODULE IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied. This module is for research stress testing only.

Scenarios Implemented:
1. Gradual Resistance Shifts: Linear ramp over configurable duration D.
2. Calibration Contamination: Early resistance shifts occurring within the
   historical calibration window (months 0-11).
3. Volume Heterogeneity (Small Sample Sizes): Stratified laboratory cohorts
   (low, medium, high volume) with over-dispersed Negative Binomial sampling.
4. Systematic Missingness (MNAR):
   - Volume-dependent reporting failures (low volume labs drop out)
   - Resistance-correlated reporting failures (overwhelmed during outbreaks)
   - Temporal block outages (system-wide IT/LIMS connectivity loss)
5. Ground-Truth Shift Magnitude Sensitivity: True delta variations in
   {0.05, 0.10, 0.15, 0.20} evaluated against frozen detector configurations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# 1. Gradual Resistance Shift Generator
# ---------------------------------------------------------------------------


@dataclass
class GradualShiftConfig:
    """
    Configuration for gradual (ramp) resistance increases.

    Parameters
    ----------
    n_labs : int (default 10)
    n_months : int (default 36)
    seed : int (default 42)
    change_point : int
        Month index at which the gradual increase begins (shift onset t*).
    ramp_duration : int
        Number of months over which resistance linearly increases (D >= 1).
        Full shift is reached at month t* + D.
    delta : float (default 0.15)
        Total asymptotic increase in resistance proportion.
    alpha_shape : float (default 2.0)
    beta_shape : float (default 8.0)
    vol_mean : float (default 200.0)
    vol_dispersion : float (default 5.0)
    missing_rate : float (default 0.05)
    vol_min : int (default 1)
    """

    n_labs: int = 10
    n_months: int = 36
    seed: int = 42
    change_point: int = 18
    ramp_duration: int = 6
    delta: float = 0.15
    alpha_shape: float = 2.0
    beta_shape: float = 8.0
    vol_mean: float = 200.0
    vol_dispersion: float = 5.0
    missing_rate: float = 0.05
    vol_min: int = 1

    def validate(self) -> None:
        if self.n_labs < 1:
            raise ValueError(f"n_labs must be >= 1, got {self.n_labs}")
        if self.n_months < 2:
            raise ValueError(f"n_months must be >= 2, got {self.n_months}")
        if not (1 <= self.change_point < self.n_months):
            raise ValueError(
                f"change_point must be in [1, {self.n_months - 1}], got {self.change_point}"
            )
        if self.ramp_duration < 1:
            raise ValueError(f"ramp_duration must be >= 1, got {self.ramp_duration}")
        if not (0.0 < self.delta <= 1.0):
            raise ValueError(f"delta must be in (0, 1], got {self.delta}")
        if not (0.0 <= self.missing_rate < 1.0):
            raise ValueError(f"missing_rate must be in [0, 1), got {self.missing_rate}")


def generate_gradual_shift(config: GradualShiftConfig) -> Tuple[pd.DataFrame, dict]:
    """
    Generate synthetic AMR series with a gradual linear ramp increase.

    Effective probability p(t) for lab i:
      t < change_point:
          p(t) = p_base
      change_point <= t < change_point + ramp_duration:
          p(t) = p_base + delta * (t - change_point) / ramp_duration
      t >= change_point + ramp_duration:
          p(t) = min(p_base + delta, 1.0)
    """
    config.validate()
    rng = np.random.default_rng(config.seed)

    seed_baseline = int(rng.integers(0, 2**31))
    seed_volume = int(rng.integers(0, 2**31))
    seed_counts = int(rng.integers(0, 2**31))
    seed_missing = int(rng.integers(0, 2**31))

    # 1. Baseline resistance proportions
    rng_baseline = np.random.default_rng(seed_baseline)
    p_baseline = rng_baseline.beta(config.alpha_shape, config.beta_shape, size=config.n_labs)

    # 2. Per-lab volume means
    rng_vol = np.random.default_rng(seed_volume)
    lab_vol_means = rng_vol.gamma(
        shape=config.vol_dispersion,
        scale=config.vol_mean / config.vol_dispersion,
        size=config.n_labs,
    )

    records = []
    rng_counts = np.random.default_rng(seed_counts)
    rng_missing = np.random.default_rng(seed_missing)

    cp = config.change_point
    d = config.ramp_duration
    delta = config.delta

    for lab_idx in range(config.n_labs):
        lab_id = f"LAB_{lab_idx + 1:02d}"
        mu = lab_vol_means[lab_idx]
        r = config.vol_dispersion
        p_nb = r / (r + mu)
        p_base = float(p_baseline[lab_idx])

        for month in range(config.n_months):
            if month < cp:
                p_eff = p_base
            elif month < cp + d:
                # Linear ramp
                progress = (month - cp) / float(d)
                p_eff = min(1.0, p_base + delta * progress)
            else:
                p_eff = min(1.0, p_base + delta)

            n_tested = int(rng_counts.negative_binomial(n=r, p=p_nb))
            n_tested = max(n_tested, config.vol_min)
            n_resistant = int(rng_counts.binomial(n=n_tested, p=p_eff))

            records.append({
                "lab_id": lab_id,
                "month": month,
                "n_tested": n_tested,
                "n_resistant": n_resistant,
                "scenario": f"gradual_shift_d{d}",
            })

    obs_df = pd.DataFrame(records)

    # Apply MCAR missingness
    if config.missing_rate > 0:
        missing_mask = rng_missing.random(len(obs_df)) < config.missing_rate
        obs_df.loc[missing_mask, ["n_tested", "n_resistant"]] = np.nan

    obs_df["n_tested"] = obs_df["n_tested"].astype("Int64")
    obs_df["n_resistant"] = obs_df["n_resistant"].astype("Int64")

    metadata = {
        "scenario": "sustained_shift",
        "shift_type": "gradual",
        "ground_truth": {
            "change_point_month": cp,
            "ramp_duration": d,
            "full_increase_month": cp + d,
            "delta": delta,
            "p_baseline": {
                f"LAB_{i+1:02d}": round(float(p_baseline[i]), 4)
                for i in range(config.n_labs)
            },
        },
        "seeds": {
            "master": config.seed,
            "baseline": seed_baseline,
            "volume": seed_volume,
            "counts": seed_counts,
            "missing": seed_missing,
        },
    }

    return obs_df, metadata


# ---------------------------------------------------------------------------
# 2. Calibration Contamination Generator
# ---------------------------------------------------------------------------


@dataclass
class ContaminatedCalibrationConfig:
    """
    Configuration for an early resistance shift occurring during calibration (months 0-11).

    Parameters
    ----------
    n_labs : int (default 10)
    n_months : int (default 36)
    seed : int (default 42)
    contamination_month : int (e.g. 3, 6, 9)
        The month during historical calibration at which resistance shifts.
    delta : float (default 0.15)
    calibration_period_end : int (default 12)
    """

    n_labs: int = 10
    n_months: int = 36
    seed: int = 42
    contamination_month: int = 6
    delta: float = 0.15
    calibration_period_end: int = 12
    alpha_shape: float = 2.0
    beta_shape: float = 8.0
    vol_mean: float = 200.0
    vol_dispersion: float = 5.0
    missing_rate: float = 0.05
    vol_min: int = 1

    def validate(self) -> None:
        if not (1 <= self.contamination_month < self.calibration_period_end):
            raise ValueError(
                f"contamination_month must be within calibration period [1, {self.calibration_period_end - 1}], "
                f"got {self.contamination_month}"
            )
        if not (0.0 < self.delta <= 1.0):
            raise ValueError(f"delta must be in (0, 1], got {self.delta}")


def generate_contaminated_calibration(
    config: ContaminatedCalibrationConfig,
) -> Tuple[pd.DataFrame, dict]:
    """
    Generate synthetic data where an AMR increase begins during historical calibration.

    Months 0 <= t < contamination_month : in-control baseline p_base
    Months t >= contamination_month     : elevated resistance min(p_base + delta, 1.0)
    """
    config.validate()
    rng = np.random.default_rng(config.seed)

    seed_baseline = int(rng.integers(0, 2**31))
    seed_volume = int(rng.integers(0, 2**31))
    seed_counts = int(rng.integers(0, 2**31))
    seed_missing = int(rng.integers(0, 2**31))

    rng_baseline = np.random.default_rng(seed_baseline)
    p_baseline = rng_baseline.beta(config.alpha_shape, config.beta_shape, size=config.n_labs)

    rng_vol = np.random.default_rng(seed_volume)
    lab_vol_means = rng_vol.gamma(
        shape=config.vol_dispersion,
        scale=config.vol_mean / config.vol_dispersion,
        size=config.n_labs,
    )

    records = []
    rng_counts = np.random.default_rng(seed_counts)
    rng_missing = np.random.default_rng(seed_missing)

    c_month = config.contamination_month
    delta = config.delta

    for lab_idx in range(config.n_labs):
        lab_id = f"LAB_{lab_idx + 1:02d}"
        mu = lab_vol_means[lab_idx]
        r = config.vol_dispersion
        p_nb = r / (r + mu)
        p_base = float(p_baseline[lab_idx])

        for month in range(config.n_months):
            if month < c_month:
                p_eff = p_base
            else:
                p_eff = min(1.0, p_base + delta)

            n_tested = int(rng_counts.negative_binomial(n=r, p=p_nb))
            n_tested = max(n_tested, config.vol_min)
            n_resistant = int(rng_counts.binomial(n=n_tested, p=p_eff))

            records.append({
                "lab_id": lab_id,
                "month": month,
                "n_tested": n_tested,
                "n_resistant": n_resistant,
                "scenario": f"calibration_contaminated_m{c_month}",
            })

    obs_df = pd.DataFrame(records)

    if config.missing_rate > 0:
        missing_mask = rng_missing.random(len(obs_df)) < config.missing_rate
        obs_df.loc[missing_mask, ["n_tested", "n_resistant"]] = np.nan

    obs_df["n_tested"] = obs_df["n_tested"].astype("Int64")
    obs_df["n_resistant"] = obs_df["n_resistant"].astype("Int64")

    metadata = {
        "scenario": "sustained_shift",
        "contamination_scenario": True,
        "ground_truth": {
            "change_point_month": c_month,
            "delta": delta,
            "calibration_period_end": config.calibration_period_end,
            "contamination_month": c_month,
            "p_baseline": {
                f"LAB_{i+1:02d}": round(float(p_baseline[i]), 4)
                for i in range(config.n_labs)
            },
        },
        "seeds": {
            "master": config.seed,
            "baseline": seed_baseline,
            "volume": seed_volume,
            "counts": seed_counts,
            "missing": seed_missing,
        },
    }

    return obs_df, metadata


# ---------------------------------------------------------------------------
# 3. Volume Heterogeneity (Small Sample Sizes) Generator
# ---------------------------------------------------------------------------


@dataclass
class VolumeStratifiedConfig:
    """
    Configuration for laboratories stratified by sampling capacity.

    Tiers:
    - 4 Low-Volume laboratories: mean volume mu = 30 (small community clinics)
    - 3 Medium-Volume laboratories: mean volume mu = 150 (district hospitals)
    - 3 High-Volume laboratories: mean volume mu = 600 (central reference centers)
    """

    n_labs: int = 10
    n_months: int = 36
    seed: int = 42
    change_point: int = 18
    delta: float = 0.15
    low_vol_mean: float = 30.0
    med_vol_mean: float = 150.0
    high_vol_mean: float = 600.0
    vol_dispersion: float = 5.0
    missing_rate: float = 0.05
    vol_min: int = 1

    def validate(self) -> None:
        if self.n_labs != 10:
            raise ValueError("VolumeStratifiedConfig is calibrated for 10 laboratories")
        if self.low_vol_mean <= 0 or self.med_vol_mean <= 0 or self.high_vol_mean <= 0:
            raise ValueError("All volume means must be > 0")


def generate_volume_stratified(
    config: VolumeStratifiedConfig,
) -> Tuple[pd.DataFrame, dict]:
    """Generate surveillance data with explicit volume tiers."""
    config.validate()
    rng = np.random.default_rng(config.seed)

    seed_baseline = int(rng.integers(0, 2**31))
    seed_counts = int(rng.integers(0, 2**31))
    seed_missing = int(rng.integers(0, 2**31))

    rng_baseline = np.random.default_rng(seed_baseline)
    p_baseline = rng_baseline.beta(2.0, 8.0, size=config.n_labs)

    # Assign tiers: Labs 1-4 Low, Labs 5-7 Med, Labs 8-10 High
    tier_assignments: Dict[str, str] = {}
    tier_means: Dict[str, float] = {}

    for i in range(config.n_labs):
        lab_id = f"LAB_{i+1:02d}"
        if i < 4:
            tier_assignments[lab_id] = "Low"
            tier_means[lab_id] = config.low_vol_mean
        elif i < 7:
            tier_assignments[lab_id] = "Medium"
            tier_means[lab_id] = config.med_vol_mean
        else:
            tier_assignments[lab_id] = "High"
            tier_means[lab_id] = config.high_vol_mean

    records = []
    rng_counts = np.random.default_rng(seed_counts)
    rng_missing = np.random.default_rng(seed_missing)

    cp = config.change_point
    delta = config.delta
    r = config.vol_dispersion

    for lab_idx in range(config.n_labs):
        lab_id = f"LAB_{lab_idx + 1:02d}"
        mu = tier_means[lab_id]
        p_nb = r / (r + mu)
        p_base = float(p_baseline[lab_idx])

        for month in range(config.n_months):
            p_eff = p_base if month < cp else min(1.0, p_base + delta)

            n_tested = int(rng_counts.negative_binomial(n=r, p=p_nb))
            n_tested = max(n_tested, config.vol_min)
            n_resistant = int(rng_counts.binomial(n=n_tested, p=p_eff))

            records.append({
                "lab_id": lab_id,
                "month": month,
                "n_tested": n_tested,
                "n_resistant": n_resistant,
                "scenario": "volume_stratified",
            })

    obs_df = pd.DataFrame(records)

    if config.missing_rate > 0:
        missing_mask = rng_missing.random(len(obs_df)) < config.missing_rate
        obs_df.loc[missing_mask, ["n_tested", "n_resistant"]] = np.nan

    obs_df["n_tested"] = obs_df["n_tested"].astype("Int64")
    obs_df["n_resistant"] = obs_df["n_resistant"].astype("Int64")

    metadata = {
        "scenario": "sustained_shift",
        "ground_truth": {
            "change_point_month": cp,
            "delta": delta,
            "tier_assignments": tier_assignments,
            "p_baseline": {
                f"LAB_{i+1:02d}": round(float(p_baseline[i]), 4)
                for i in range(config.n_labs)
            },
        },
        "seeds": {
            "master": config.seed,
            "baseline": seed_baseline,
            "counts": seed_counts,
            "missing": seed_missing,
        },
    }

    return obs_df, metadata


# ---------------------------------------------------------------------------
# 4. Systematic Missingness (MNAR) Generator
# ---------------------------------------------------------------------------


@dataclass
class SystematicMissingConfig:
    """
    Configuration for Missing-Not-At-Random (MNAR) surveillance scenarios.

    Mechanisms:
    - 'volume_dependent'      : probability of missing is inversely proportional
                                to sample volume (small batches lost in transit)
    - 'resistance_correlated' : probability of missing increases during elevated
                                resistance periods (overwhelmed during outbreaks)
    - 'temporal_outage'       : sustained multi-month reporting blackout
                                (e.g., LIMS system transition during months 14-18)
    """

    n_labs: int = 10
    n_months: int = 36
    seed: int = 42
    change_point: int = 18
    delta: float = 0.15
    mechanism: str = "volume_dependent"
    alpha_shape: float = 2.0
    beta_shape: float = 8.0
    vol_mean: float = 200.0
    vol_dispersion: float = 5.0
    vol_min: int = 1

    def validate(self) -> None:
        valid_mechs = {"volume_dependent", "resistance_correlated", "temporal_outage"}
        if self.mechanism not in valid_mechs:
            raise ValueError(
                f"mechanism must be one of {valid_mechs}, got '{self.mechanism}'"
            )


def generate_systematic_missingness(
    config: SystematicMissingConfig,
) -> Tuple[pd.DataFrame, dict]:
    """Generate surveillance data subjected to systematic MNAR mechanisms."""
    config.validate()
    rng = np.random.default_rng(config.seed)

    seed_baseline = int(rng.integers(0, 2**31))
    seed_volume = int(rng.integers(0, 2**31))
    seed_counts = int(rng.integers(0, 2**31))
    seed_missing = int(rng.integers(0, 2**31))

    rng_baseline = np.random.default_rng(seed_baseline)
    p_baseline = rng_baseline.beta(config.alpha_shape, config.beta_shape, size=config.n_labs)

    rng_vol = np.random.default_rng(seed_volume)
    lab_vol_means = rng_vol.gamma(
        shape=config.vol_dispersion,
        scale=config.vol_mean / config.vol_dispersion,
        size=config.n_labs,
    )

    records = []
    rng_counts = np.random.default_rng(seed_counts)

    cp = config.change_point
    delta = config.delta
    r = config.vol_dispersion

    for lab_idx in range(config.n_labs):
        lab_id = f"LAB_{lab_idx + 1:02d}"
        mu = lab_vol_means[lab_idx]
        p_nb = r / (r + mu)
        p_base = float(p_baseline[lab_idx])

        for month in range(config.n_months):
            p_eff = p_base if month < cp else min(1.0, p_base + delta)

            n_tested = int(rng_counts.negative_binomial(n=r, p=p_nb))
            n_tested = max(n_tested, config.vol_min)
            n_resistant = int(rng_counts.binomial(n=n_tested, p=p_eff))

            records.append({
                "lab_id": lab_id,
                "month": month,
                "n_tested": n_tested,
                "n_resistant": n_resistant,
                "scenario": f"mnar_{config.mechanism}",
            })

    obs_df = pd.DataFrame(records)
    rng_missing = np.random.default_rng(seed_missing)

    # Apply MNAR mechanism
    missing_flags = np.zeros(len(obs_df), dtype=bool)

    if config.mechanism == "volume_dependent":
        # Low monthly volume has high probability of being missing
        vols = obs_df["n_tested"].to_numpy()
        q25 = np.percentile(vols, 25)
        for idx, vol in enumerate(vols):
            prob = 0.25 if vol <= q25 else 0.02
            missing_flags[idx] = rng_missing.random() < prob

    elif config.mechanism == "resistance_correlated":
        # Resistance spikes overburden labs, increasing non-reporting
        for idx, row in obs_df.iterrows():
            prop = row["n_resistant"] / row["n_tested"]
            prob = 0.28 if prop >= 0.25 else 0.02
            missing_flags[idx] = rng_missing.random() < prob

    elif config.mechanism == "temporal_outage":
        # Months 14-18 suffer infrastructure/LIMS connectivity outage across 60% of labs
        affected_labs = {"LAB_01", "LAB_03", "LAB_05", "LAB_06", "LAB_08", "LAB_10"}
        for idx, row in obs_df.iterrows():
            if row["lab_id"] in affected_labs and 14 <= row["month"] <= 18:
                # 80% dropout during outage
                missing_flags[idx] = rng_missing.random() < 0.80
            else:
                missing_flags[idx] = rng_missing.random() < 0.02

    obs_df.loc[missing_flags, ["n_tested", "n_resistant"]] = np.nan
    obs_df["n_tested"] = obs_df["n_tested"].astype("Int64")
    obs_df["n_resistant"] = obs_df["n_resistant"].astype("Int64")

    metadata = {
        "scenario": "sustained_shift",
        "missing_mechanism": config.mechanism,
        "ground_truth": {
            "change_point_month": cp,
            "delta": delta,
            "p_baseline": {
                f"LAB_{i+1:02d}": round(float(p_baseline[i]), 4)
                for i in range(config.n_labs)
            },
        },
        "seeds": {
            "master": config.seed,
            "baseline": seed_baseline,
            "volume": seed_volume,
            "counts": seed_counts,
            "missing": seed_missing,
        },
    }

    return obs_df, metadata

