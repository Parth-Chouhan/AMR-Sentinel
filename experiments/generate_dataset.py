"""
experiments/generate_dataset.py
================================
Canonical script to generate and save the AMR Sentinel synthetic dataset.

Run:
    python experiments/generate_dataset.py

Output files:
    data/synthetic/observations.csv         -- Surveillance records (no ground truth)
    data/synthetic/simulation_metadata.json -- Ground-truth parameters (research only)
    data/synthetic/validation_report.txt    -- Integrity validation summary

ALL DATA PRODUCED IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied. This script is for research and prototyping only.

Reproducing the canonical dataset:
    The dataset is fully determined by the random seeds embedded in the
    configuration below. Changing any configuration value will produce
    a different dataset; the simulation_metadata.json records the exact
    seeds used.
"""

import sys
import os
from pathlib import Path

# Allow running from the project root or from experiments/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator import GeneratorConfig, SyntheticAMRGenerator, save_dataset
from src.validator import DataValidator

OUTPUT_DIR = PROJECT_ROOT / "data" / "synthetic"

# ---------------------------------------------------------------------------
# Scenario 1: Stable (no resistance shift)
# ---------------------------------------------------------------------------
STABLE_CONFIG = GeneratorConfig(
    n_labs=10,
    n_months=36,
    scenario="stable",
    seed=42,
    alpha_shape=2.0,
    beta_shape=8.0,
    vol_mean=200.0,
    vol_dispersion=5.0,
    missing_rate=0.05,
)

# ---------------------------------------------------------------------------
# Scenario 2: Sustained shift (change-point at month 18)
# ---------------------------------------------------------------------------
SHIFT_CONFIG = GeneratorConfig(
    n_labs=10,
    n_months=36,
    scenario="sustained_shift",
    seed=42,
    alpha_shape=2.0,
    beta_shape=8.0,
    vol_mean=200.0,
    vol_dispersion=5.0,
    missing_rate=0.05,
    change_point=18,
    delta=0.15,
)


def run(verbose: bool = True) -> None:
    validator = DataValidator(missing_rate_tol=0.06)
    report_lines = [
        "AMR Sentinel — Synthetic Dataset Generation Report",
        "=" * 55,
        "SYNTHETIC DATA NOTICE: all records are programmatically",
        "generated. No real patient data is used.",
        "",
    ]

    for cfg, label, obs_fn, meta_fn in [
        (STABLE_CONFIG, "stable", "observations_stable.csv", "metadata_stable.json"),
        (SHIFT_CONFIG, "sustained_shift", "observations_shift.csv", "metadata_shift.json"),
    ]:
        gen = SyntheticAMRGenerator(cfg)
        obs_df, metadata = gen.generate()
        obs_path, meta_path = save_dataset(
            obs_df, metadata, OUTPUT_DIR, obs_filename=obs_fn, meta_filename=meta_fn
        )

        result = validator.validate(obs_df, expected_missing_rate=cfg.missing_rate)

        summary = [
            f"Scenario : {label}",
            f"  Rows   : {len(obs_df)}",
            f"  Labs   : {obs_df['lab_id'].nunique()}",
            f"  Months : {obs_df['month'].nunique()}",
            f"  Missing n_tested rows : {obs_df['n_tested'].isna().sum()}",
            f"  Validation : {'PASSED' if result.passed else 'FAILED'}",
        ]
        if result.errors:
            for e in result.errors:
                summary.append(f"    [ERROR] {e}")
        if result.warnings:
            for w in result.warnings:
                summary.append(f"    [WARN]  {w}")
        summary += [
            f"  Saved observations -> {obs_path.relative_to(PROJECT_ROOT)}",
            f"  Saved metadata     -> {meta_path.relative_to(PROJECT_ROOT)}",
            "",
        ]

        report_lines.extend(summary)
        if verbose:
            print("\n".join(summary))

        if not result.passed:
            print(f"[FATAL] Validation failed for scenario '{label}'. Aborting.")
            sys.exit(1)

    report_path = OUTPUT_DIR / "validation_report.txt"
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report_lines))

    if verbose:
        print(f"Validation report saved -> data/synthetic/validation_report.txt")
        print("\nDataset generation complete.")


if __name__ == "__main__":
    run(verbose=True)
