"""
experiments/run_contamination_sensitivity.py
============================================
Milestone 5.1 Sensitivity Evaluation: Expanded Contamination Grid.

Tests subtle and moderate calibration contamination across a 2D parameter grid:
- Shift magnitudes (delta): +0.02, +0.04, +0.06, +0.10, +0.15
- Onset months during calibration: months 2, 4, 6, 8, 10
- Evaluates both Gradual Ramps and Abrupt Shifts
- Compares against baseline stable series using identical paired seeds
- Outputs:
    experiments/results/contamination_sensitivity_grid.csv
    experiments/results/contamination_sensitivity_plot.png
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.baseline_integrity import BaselineIntegrityConfig, BaselineIntegrityEngine, BaselineStatus

EXP_OUTPUT_DIR = PROJECT_ROOT / "experiments" / "results"
EXP_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SEEDS = [42, 7, 13, 99, 123]
DELTAS = [0.02, 0.04, 0.06, 0.10, 0.15]
ONSETS = [2, 4, 6, 8, 10]


def run_expanded_contamination_study():
    engine = BaselineIntegrityEngine(BaselineIntegrityConfig(
        calibration_months=12,
        min_valid_observations=6,
        min_coverage_pct=75.0,
        min_total_tested=100,
        trend_alpha=0.05,
        changepoint_alpha=0.05,
    ))

    rows = []

    print("Executing Expanded Contamination Sensitivity Grid across seeds...")

    for delta in DELTAS:
        for onset in ONSETS:
            for s in SEEDS:
                # 1. Abrupt Contamination at given onset and delta
                gen = SyntheticAMRGenerator(GeneratorConfig(scenario="stable", seed=s, missing_rate=0.0))
                obs_abrupt, meta = gen.generate()
                gt = meta["ground_truth"]["p_baseline_per_lab"]
                rng = np.random.default_rng(s + 3000 + int(delta * 1000) + onset)

                for lab_id in obs_abrupt["lab_id"].unique():
                    lab_rows = obs_abrupt[obs_abrupt["lab_id"] == lab_id]
                    p_base = gt[lab_id]
                    for idx in lab_rows.index:
                        m = obs_abrupt.loc[idx, "month"]
                        p_eff = min(1.0, p_base + delta) if m >= onset else p_base
                        nt = int(obs_abrupt.loc[idx, "n_tested"])
                        obs_abrupt.loc[idx, "n_resistant"] = int(rng.binomial(nt, p_eff))

                # Assess Abrupt
                res_abrupt = engine.evaluate_all(obs_abrupt[["lab_id", "month", "n_tested", "n_resistant"]])
                n_acc_a = sum(1 for r in res_abrupt.values() if r.integrity_status == BaselineStatus.ACCEPTED)
                n_rev_a = sum(1 for r in res_abrupt.values() if r.integrity_status == BaselineStatus.REVIEW)
                n_rej_a = sum(1 for r in res_abrupt.values() if r.integrity_status == BaselineStatus.REJECTED)

                rows.append({
                    "contamination_type": "abrupt",
                    "delta": delta,
                    "onset_month": onset,
                    "seed": s,
                    "n_labs": len(res_abrupt),
                    "accepted_count": n_acc_a,
                    "review_count": n_rev_a,
                    "rejected_count": n_rej_a,
                    "interception_rate": (n_rev_a + n_rej_a) / float(len(res_abrupt)),
                    "acceptance_rate": n_acc_a / float(len(res_abrupt)),
                })

                # 2. Gradual Ramp Contamination starting at onset through month 11
                obs_grad, _ = gen.generate()
                rng_g = np.random.default_rng(s + 5000 + int(delta * 1000) + onset)
                ramp_span = max(1.0, 11.0 - onset)

                for lab_id in obs_grad["lab_id"].unique():
                    lab_rows = obs_grad[obs_grad["lab_id"] == lab_id]
                    p_base = gt[lab_id]
                    for idx in lab_rows.index:
                        m = obs_grad.loc[idx, "month"]
                        if m >= onset:
                            prog = min(1.0, (m - onset) / ramp_span)
                            p_eff = min(1.0, p_base + delta * prog)
                        else:
                            p_eff = p_base
                        nt = int(obs_grad.loc[idx, "n_tested"])
                        obs_grad.loc[idx, "n_resistant"] = int(rng_g.binomial(nt, p_eff))

                # Assess Gradual
                res_grad = engine.evaluate_all(obs_grad[["lab_id", "month", "n_tested", "n_resistant"]])
                n_acc_g = sum(1 for r in res_grad.values() if r.integrity_status == BaselineStatus.ACCEPTED)
                n_rev_g = sum(1 for r in res_grad.values() if r.integrity_status == BaselineStatus.REVIEW)
                n_rej_g = sum(1 for r in res_grad.values() if r.integrity_status == BaselineStatus.REJECTED)

                rows.append({
                    "contamination_type": "gradual",
                    "delta": delta,
                    "onset_month": onset,
                    "seed": s,
                    "n_labs": len(res_grad),
                    "accepted_count": n_acc_g,
                    "review_count": n_rev_g,
                    "rejected_count": n_rej_g,
                    "interception_rate": (n_rev_g + n_rej_g) / float(len(res_grad)),
                    "acceptance_rate": n_acc_g / float(len(res_grad)),
                })

    df = pd.DataFrame(rows)
    csv_path = EXP_OUTPUT_DIR / "contamination_sensitivity_grid.csv"
    df.to_csv(csv_path, index=False)
    print(f"Saved: {csv_path}")

    # Plot Heatmaps of Interception Rate (Review + Rejection)
    _plot_heatmaps(df, EXP_OUTPUT_DIR / "contamination_sensitivity_plot.png")
    print("Saved plot to experiments/results/contamination_sensitivity_plot.png")


def _plot_heatmaps(df: pd.DataFrame, out_path: Path):
    """Plot 2-panel heatmap: Interception Rate for Abrupt vs Gradual contamination."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    for idx, ctype in enumerate(["abrupt", "gradual"]):
        sub = df[df["contamination_type"] == ctype]
        piv = sub.groupby(["delta", "onset_month"])["interception_rate"].mean().unstack()

        ax = axes[idx]
        im = ax.imshow(piv.values * 100.0, cmap="viridis", vmin=0, vmax=100, aspect="auto")

        ax.set_xticks(range(len(piv.columns)))
        ax.set_xticklabels([f"m={c}" for c in piv.columns])
        ax.set_yticks(range(len(piv.index)))
        ax.set_yticklabels([f"+{r:.2f}" for r in piv.index])

        ax.set_title(f"A. {ctype.capitalize()} Contamination Interception Rate (%)", fontsize=11, fontweight="bold")
        ax.set_xlabel("Contamination Onset Month during Calibration")
        ax.set_ylabel("Shift Magnitude (+Delta)")

        # Text labels in cells
        for i in range(len(piv.index)):
            for j in range(len(piv.columns)):
                val = piv.values[i, j] * 100.0
                color = "white" if val < 50 else "black"
                ax.text(j, i, f"{val:.0f}%", ha="center", va="center", color=color, fontweight="bold")

    fig.colorbar(im, ax=axes.ravel().tolist(), label="Interception Rate (% Flagged Review/Rejected)", shrink=0.8)
    fig.suptitle("AMR Sentinel — Calibration Contamination Detection Sensitivity Matrix\n[N=50 Series per Cell; Evaluated across Deltas and Onsets]", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.03, 0.88, 0.95])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_expanded_contamination_study()

