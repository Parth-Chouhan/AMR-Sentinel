"""
src/generator.py
================
Reproducible synthetic AMR surveillance data generator.

ALL DATA PRODUCED BY THIS MODULE IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied. This module is for research purposes only.

Statistical model
-----------------
Labs          : 10 synthetic laboratories
Time          : 36 monthly periods (t = 0 … 35)
Baseline p    : p_baseline_i ~ Beta(alpha_shape, beta_shape)  [per-lab draw]
Denominator   : n_tested_i(t) ~ NegativeBinomial(mu=volume_i, dispersion=vol_dispersion)
Numerator     : n_resistant_i(t) ~ Binomial(n=n_tested_i(t), p=p_i(t))

Scenarios
---------
stable          : p_i(t) = p_baseline_i  for all t
sustained_shift : p_i(t) = p_baseline_i  for t < change_point
                  p_i(t) = min(p_baseline_i + delta, 1.0)  for t >= change_point

Missingness
-----------
MCAR Bernoulli mask applied with probability = missing_rate.
Missing rows have n_tested = NaN and n_resistant = NaN.

Ground-truth separation
-----------------------
generate() returns (observations_df, metadata_dict).
observations_df contains ONLY: lab_id, month, n_tested, n_resistant, scenario.
metadata_dict contains change-point, per-lab baseline p, shift delta, and seeds.
metadata_dict must NEVER be used as detector input features.
"""

from __future__ import annotations

import json
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Parameter dataclass
# ---------------------------------------------------------------------------

@dataclass
class GeneratorConfig:
    """
    Configuration for the synthetic AMR data generator.

    Parameters
    ----------
    n_labs : int
        Number of synthetic laboratories. Must be >= 1.
    n_months : int
        Number of monthly time periods. Must be >= 2.
    scenario : str
        One of {'stable', 'sustained_shift'}.
    seed : int
        Master random seed for reproducibility.
    alpha_shape : float
        Alpha parameter of Beta distribution for baseline resistance
        proportions. Must be > 0.
    beta_shape : float
        Beta parameter of Beta distribution for baseline resistance
        proportions. Must be > 0.
    vol_mean : float
        Mean monthly sample volume per laboratory (mu of NegBin).
        Must be > 0.
    vol_dispersion : float
        Dispersion parameter r of the Negative Binomial for sample
        volumes. Larger r → less over-dispersion. Must be > 0.
    missing_rate : float
        Probability in [0, 1) that any single monthly lab report is
        missing (MCAR). 0 means no missingness.
    change_point : Optional[int]
        Month index at which the sustained shift begins (0-indexed).
        Required and must be in [1, n_months - 1] when
        scenario == 'sustained_shift'. Ignored for 'stable'.
    delta : float
        Additive shift in resistance proportion applied after the
        change-point (sustained_shift only). Must be in (0, 1].
    vol_min : int
        Minimum clipped n_tested per row (before NaN mask). Must be >= 1.
    """

    n_labs: int = 10
    n_months: int = 36
    scenario: str = "stable"
    seed: int = 42
    alpha_shape: float = 2.0
    beta_shape: float = 8.0
    vol_mean: float = 200.0
    vol_dispersion: float = 5.0
    missing_rate: float = 0.05
    change_point: Optional[int] = None
    delta: float = 0.15
    vol_min: int = 1

    def validate(self) -> None:
        """Raise ValueError for any invalid parameter combination."""
        if self.n_labs < 1:
            raise ValueError(f"n_labs must be >= 1, got {self.n_labs}")
        if self.n_months < 2:
            raise ValueError(f"n_months must be >= 2, got {self.n_months}")
        if self.scenario not in ("stable", "sustained_shift"):
            raise ValueError(
                f"scenario must be 'stable' or 'sustained_shift', got '{self.scenario}'"
            )
        if self.alpha_shape <= 0:
            raise ValueError(f"alpha_shape must be > 0, got {self.alpha_shape}")
        if self.beta_shape <= 0:
            raise ValueError(f"beta_shape must be > 0, got {self.beta_shape}")
        if self.vol_mean <= 0:
            raise ValueError(f"vol_mean must be > 0, got {self.vol_mean}")
        if self.vol_dispersion <= 0:
            raise ValueError(f"vol_dispersion must be > 0, got {self.vol_dispersion}")
        if not (0.0 <= self.missing_rate < 1.0):
            raise ValueError(
                f"missing_rate must be in [0, 1), got {self.missing_rate}"
            )
        if self.vol_min < 1:
            raise ValueError(f"vol_min must be >= 1, got {self.vol_min}")

        if self.scenario == "sustained_shift":
            if self.change_point is None:
                raise ValueError(
                    "change_point must be specified for scenario='sustained_shift'"
                )
            if not (1 <= self.change_point <= self.n_months - 1):
                raise ValueError(
                    f"change_point must be in [1, n_months-1] = "
                    f"[1, {self.n_months - 1}], got {self.change_point}"
                )
            if not (0.0 < self.delta <= 1.0):
                raise ValueError(
                    f"delta must be in (0, 1] for sustained_shift, got {self.delta}"
                )


# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------

class SyntheticAMRGenerator:
    """
    Reproducible synthetic aggregate AMR surveillance data generator.

    Usage
    -----
    >>> cfg = GeneratorConfig(scenario='sustained_shift', change_point=18, seed=42)
    >>> gen = SyntheticAMRGenerator(cfg)
    >>> obs_df, metadata = gen.generate()

    Notes
    -----
    The returned ``obs_df`` contains ONLY observed surveillance columns.
    The returned ``metadata`` dict contains ground-truth information.
    Never expose ``metadata`` as detector input features.
    """

    def __init__(self, config: GeneratorConfig) -> None:
        config.validate()
        self.config = config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self) -> tuple[pd.DataFrame, dict]:
        """
        Generate synthetic AMR surveillance data.

        Returns
        -------
        observations : pd.DataFrame
            Columns: lab_id (str), month (int), n_tested (float/Int64),
            n_resistant (float/Int64), scenario (str).
            Missing rows have NaN for n_tested and n_resistant.
        metadata : dict
            Ground-truth information (change-point, per-lab baseline p,
            shift delta, seeds).  Must NOT be passed to detection algorithms.
        """
        cfg = self.config
        rng = np.random.default_rng(cfg.seed)

        # Separate seeds for each stochastic component to ensure
        # independence and full reproducibility.
        seed_baseline = int(rng.integers(0, 2**31))
        seed_volume = int(rng.integers(0, 2**31))
        seed_counts = int(rng.integers(0, 2**31))
        seed_missing = int(rng.integers(0, 2**31))

        # 1. Draw per-lab baseline resistance proportions
        rng_baseline = np.random.default_rng(seed_baseline)
        p_baseline = rng_baseline.beta(cfg.alpha_shape, cfg.beta_shape, size=cfg.n_labs)

        # 2. Draw per-lab mean volumes (slight heterogeneity via Gamma jitter)
        rng_vol = np.random.default_rng(seed_volume)
        lab_vol_means = rng_vol.gamma(
            shape=cfg.vol_dispersion,
            scale=cfg.vol_mean / cfg.vol_dispersion,
            size=cfg.n_labs,
        )

        # 3. Build observation grid
        records = []
        rng_counts = np.random.default_rng(seed_counts)
        rng_missing = np.random.default_rng(seed_missing)

        for lab_idx in range(cfg.n_labs):
            lab_id = f"LAB_{lab_idx + 1:02d}"
            mu = lab_vol_means[lab_idx]

            # NegBin parameterisation: p_nb = r / (r + mu), where r = vol_dispersion
            r = cfg.vol_dispersion
            p_nb = r / (r + mu)  # numpy NegBin uses (n=r, p=p_nb)

            for month in range(cfg.n_months):
                # Determine effective resistance proportion at this time
                p_eff = self._effective_p(p_baseline[lab_idx], month)

                # Draw n_tested from Negative Binomial
                n_tested = int(rng_counts.negative_binomial(n=r, p=p_nb))
                n_tested = max(n_tested, cfg.vol_min)  # enforce minimum

                # Draw n_resistant from Binomial
                n_resistant = int(rng_counts.binomial(n=n_tested, p=p_eff))

                records.append(
                    {
                        "lab_id": lab_id,
                        "month": month,
                        "n_tested": n_tested,
                        "n_resistant": n_resistant,
                        "scenario": cfg.scenario,
                    }
                )

        obs_df = pd.DataFrame(records)

        # 4. Apply MCAR missingness mask
        if cfg.missing_rate > 0:
            n_rows = len(obs_df)
            missing_mask = rng_missing.random(n_rows) < cfg.missing_rate
            obs_df.loc[missing_mask, ["n_tested", "n_resistant"]] = np.nan

        # 5. Cast numeric columns (nullable int so NaN is representable)
        obs_df["n_tested"] = obs_df["n_tested"].astype("Int64")
        obs_df["n_resistant"] = obs_df["n_resistant"].astype("Int64")

        # 6. Build metadata (ground truth — separate from observations)
        metadata = self._build_metadata(
            p_baseline=p_baseline,
            lab_vol_means=lab_vol_means,
            seeds={
                "master": cfg.seed,
                "baseline": seed_baseline,
                "volume": seed_volume,
                "counts": seed_counts,
                "missing": seed_missing,
            },
        )

        return obs_df, metadata

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _effective_p(self, p_baseline: float, month: int) -> float:
        """Return the effective resistance proportion for a given month."""
        cfg = self.config
        if cfg.scenario == "stable":
            return float(p_baseline)
        # sustained_shift
        if month >= cfg.change_point:
            return float(min(p_baseline + cfg.delta, 1.0))
        return float(p_baseline)

    def _build_metadata(
        self,
        p_baseline: np.ndarray,
        lab_vol_means: np.ndarray,
        seeds: dict,
    ) -> dict:
        """
        Build ground-truth metadata dictionary.

        This output is strictly for research / evaluation purposes.
        It must NEVER be passed as input features to a detection algorithm.
        """
        cfg = self.config
        meta = {
            "synthetic_data_notice": (
                "All data is entirely synthetic. "
                "No real patient records are used or implied."
            ),
            "generator_version": "0.1",
            "scenario": cfg.scenario,
            "n_labs": cfg.n_labs,
            "n_months": cfg.n_months,
            "seeds": seeds,
            "distributional_parameters": {
                "alpha_shape": cfg.alpha_shape,
                "beta_shape": cfg.beta_shape,
                "vol_mean": cfg.vol_mean,
                "vol_dispersion": cfg.vol_dispersion,
                "missing_rate": cfg.missing_rate,
                "vol_min": cfg.vol_min,
            },
            "ground_truth": {
                "WARNING": (
                    "This section contains ground-truth change-point information. "
                    "It must NOT be used as a detector input feature."
                ),
                "change_point_month": cfg.change_point if cfg.scenario == "sustained_shift" else None,
                "delta": cfg.delta if cfg.scenario == "sustained_shift" else 0.0,
                "p_baseline_per_lab": {
                    f"LAB_{i + 1:02d}": round(float(p), 6)
                    for i, p in enumerate(p_baseline)
                },
                "lab_vol_mean_per_lab": {
                    f"LAB_{i + 1:02d}": round(float(v), 4)
                    for i, v in enumerate(lab_vol_means)
                },
            },
            "assumptions_and_limitations": [
                "Missingness is MCAR; real AMR missingness is often MNAR.",
                "Sustained shift is instantaneous and uniform across all labs.",
                "No seasonality modelled in sample volumes.",
                "Simulated performance does not demonstrate clinical effectiveness.",
            ],
        }
        return meta


# ---------------------------------------------------------------------------
# Convenience save function
# ---------------------------------------------------------------------------

def save_dataset(
    obs_df: pd.DataFrame,
    metadata: dict,
    output_dir: str | Path,
    obs_filename: str = "observations.csv",
    meta_filename: str = "simulation_metadata.json",
) -> tuple[Path, Path]:
    """
    Save observations and metadata to disk.

    Parameters
    ----------
    obs_df : pd.DataFrame
        Observations from SyntheticAMRGenerator.generate().
    metadata : dict
        Metadata from SyntheticAMRGenerator.generate().
    output_dir : str or Path
        Directory to write files into (created if absent).
    obs_filename : str
        CSV filename for observations.
    meta_filename : str
        JSON filename for metadata.

    Returns
    -------
    obs_path, meta_path : tuple[Path, Path]
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    obs_path = output_dir / obs_filename
    meta_path = output_dir / meta_filename

    obs_df.to_csv(obs_path, index=False)
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)

    return obs_path, meta_path
