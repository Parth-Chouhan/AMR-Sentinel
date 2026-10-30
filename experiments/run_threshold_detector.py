"""
experiments/run_threshold_detector.py
======================================
Experiment: Fixed-threshold baseline detector on synthetic AMR data.

Run:
    python experiments/run_threshold_detector.py

Outputs (written to data/synthetic/):
    detection_results_stable.csv   -- Per-row scored results, stable scenario
    detection_results_shift.csv    -- Per-row scored results, shift scenario
    detection_summary.txt          -- Alert counts and disposition breakdown
    threshold_plot_stable.png      -- Resistance proportion plot, stable
    threshold_plot_shift.png       -- Resistance proportion plot, shift

SYNTHETIC DATA NOTICE
---------------------
All data processed and displayed by this script is entirely synthetic.
No real patient records, clinical isolates, or identifiable health data
are used or implied.

Scientific disclaimer
---------------------
The fixed-threshold detector is a deliberately simple baseline method
used as a comparison reference. It applies a single configurable
resistance-proportion threshold (an experimental engineering parameter)
to each observation independently.

A threshold crossing is NOT:
  - A confirmed outbreak
  - Evidence of clinically meaningful AMR increase
  - A validated epidemiological alert

The threshold value (0.30) is chosen for engineering evaluation purposes
in synthetic simulation and has no clinical validation.

Ground-truth separation
-----------------------
The detector receives only observed columns: lab_id, month, n_tested,
n_resistant, scenario. Simulation metadata (change-point, per-lab
baseline p, delta) is used ONLY to annotate the evaluation plot after
detection is complete. It is never used as a detector input.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for server/script use
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.detector_threshold import (
    FixedThresholdDetector,
    ThresholdDetectorConfig,
    DISP_SCORED,
    DISP_SKIPPED,
    DISP_INVALID,
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "synthetic"
THRESHOLD = 0.30

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

def load_observations(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    # Ensure only pure detector inputs are passed — no ground truth, no shift month, no scenario label
    input_cols = ["lab_id", "month", "n_tested", "n_resistant"]
    missing = set(input_cols) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in {path.name}: {missing}")
    return df[input_cols]


# ---------------------------------------------------------------------------
# Plot helper
# ---------------------------------------------------------------------------

def plot_resistance_proportions(
    result_df: pd.DataFrame,
    threshold: float,
    title: str,
    output_path: Path,
    change_point_month: int | None = None,
) -> None:
    """
    Plot per-lab observed resistance proportions against the threshold.

    Parameters
    ----------
    result_df : pd.DataFrame
        Detection results (output of FixedThresholdDetector.detect).
    threshold : float
        Configured threshold line to draw.
    title : str
        Plot title.
    output_path : Path
        File path to save the figure.
    change_point_month : int or None
        If provided, draw a vertical dashed line at this month.
        This value is taken from simulation metadata for annotation only
        and is NOT used by the detector.
    """
    labs = sorted(result_df["lab_id"].unique())
    n_labs = len(labs)

    n_cols = 2
    n_rows = int(np.ceil(n_labs / n_cols))
    fig, axes = plt.subplots(
        n_rows, n_cols,
        figsize=(12, 3.2 * n_rows),
        sharex=False,
        sharey=True,
    )
    axes_flat = np.array(axes).flatten()

    synthetic_notice = (
        "SYNTHETIC DATA — research prototype — not for clinical use\n"
        "Threshold is an experimental engineering parameter, not a clinical guideline."
    )

    for ax_idx, lab in enumerate(labs):
        ax = axes_flat[ax_idx]
        lab_df = result_df[result_df["lab_id"] == lab].sort_values("month")

        scored = lab_df[lab_df["disposition"] == DISP_SCORED]
        skipped = lab_df[lab_df["disposition"] == DISP_SKIPPED]
        invalid = lab_df[lab_df["disposition"] == DISP_INVALID]

        # Plot scored points: alerts in red, non-alerts in steelblue
        alerted = scored[scored["alert"] == True]
        not_alerted = scored[scored["alert"] == False]

        ax.scatter(
            not_alerted["month"], not_alerted["observed_proportion"],
            color="steelblue", s=28, zorder=3, label="observed (no alert)"
        )
        ax.scatter(
            alerted["month"], alerted["observed_proportion"],
            color="crimson", s=40, marker="^", zorder=4, label="ALERT"
        )

        # Skipped and invalid rows shown as grey ticks at bottom
        for m in skipped["month"]:
            ax.axvline(m, color="grey", linewidth=0.6, alpha=0.5, ymin=0, ymax=0.06)
        for m in invalid["month"]:
            ax.axvline(m, color="orange", linewidth=0.8, alpha=0.7, ymin=0, ymax=0.06)

        # Threshold line
        ax.axhline(
            threshold, color="darkorange", linewidth=1.4, linestyle="--",
            label=f"threshold={threshold:.2f} (experimental)"
        )

        # Change-point annotation (from metadata — plot only, not detector input)
        if change_point_month is not None:
            ax.axvline(
                change_point_month, color="purple", linewidth=1.2,
                linestyle=":", alpha=0.8,
                label=f"ground-truth shift (month {change_point_month})\n[annotation only — not detector input]"
            )

        ax.set_title(lab, fontsize=9, fontweight="bold")
        ax.set_xlabel("Month", fontsize=8)
        ax.set_ylabel("Resistance proportion", fontsize=8)
        ax.set_ylim(-0.02, 1.02)
        ax.tick_params(labelsize=7)
        ax.grid(True, alpha=0.25)

    # Hide unused subplots
    for ax_idx in range(len(labs), len(axes_flat)):
        axes_flat[ax_idx].set_visible(False)

    # Global legend from first subplot
    handles, labels_leg = axes_flat[0].get_legend_handles_labels()
    fig.legend(
        handles, labels_leg,
        loc="lower center",
        ncol=3,
        fontsize=7.5,
        bbox_to_anchor=(0.5, -0.03),
    )

    fig.suptitle(title, fontsize=11, fontweight="bold", y=1.01)
    fig.text(
        0.5, -0.06, synthetic_notice,
        ha="center", fontsize=7.5, color="dimgray", style="italic",
        wrap=True,
    )

    plt.tight_layout()
    fig.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"  Plot saved -> {output_path.relative_to(PROJECT_ROOT)}")


# ---------------------------------------------------------------------------
# Summary report
# ---------------------------------------------------------------------------

def build_summary(
    label: str,
    result_df: pd.DataFrame,
    threshold: float,
) -> list[str]:
    total = len(result_df)
    scored = (result_df["disposition"] == DISP_SCORED).sum()
    skipped = (result_df["disposition"] == DISP_SKIPPED).sum()
    invalid = (result_df["disposition"] == DISP_INVALID).sum()
    alerts = result_df["alert"].sum()

    scored_df = result_df[result_df["disposition"] == DISP_SCORED]
    alert_rate = alerts / scored if scored > 0 else float("nan")

    lines = [
        f"Scenario : {label}",
        f"  Threshold (experimental) : {threshold:.4f}",
        f"  Total rows               : {total}",
        f"  Scored                   : {scored}",
        f"  Skipped (missing)        : {skipped}",
        f"  Invalid                  : {invalid}",
        f"  Alerts fired             : {int(alerts)}",
        f"  Alert rate (scored only) : {alert_rate:.4f}",
        "",
    ]
    return lines


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(verbose: bool = True) -> None:
    cfg = ThresholdDetectorConfig(threshold=THRESHOLD)
    cfg.validate()
    det = FixedThresholdDetector(cfg)

    report_lines = [
        "AMR Sentinel — Fixed-Threshold Baseline Detector Results",
        "=" * 57,
        "SYNTHETIC DATA NOTICE: all records are programmatically generated.",
        "No real patient data is used.",
        "",
        "DISCLAIMER: The fixed-threshold detector is a deliberately simple",
        "baseline comparison method. Threshold crossings are NOT confirmed",
        "outbreaks or clinically validated alerts.",
        "",
    ]

    scenarios = [
        {
            "label": "stable",
            "obs_file": "observations_stable.csv",
            "meta_file": "metadata_stable.json",
            "results_file": "detection_results_stable.csv",
            "plot_file": "threshold_plot_stable.png",
            "plot_title": "Fixed-Threshold Detector — Stable Scenario [SYNTHETIC]",
        },
        {
            "label": "sustained_shift",
            "obs_file": "observations_shift.csv",
            "meta_file": "metadata_shift.json",
            "results_file": "detection_results_shift.csv",
            "plot_file": "threshold_plot_shift.png",
            "plot_title": "Fixed-Threshold Detector — Sustained Shift Scenario [SYNTHETIC]",
        },
    ]

    import json

    for sc in scenarios:
        obs_path = OUTPUT_DIR / sc["obs_file"]
        if not obs_path.exists():
            print(f"[WARN] {obs_path.name} not found. Run experiments/generate_dataset.py first.")
            continue

        if verbose:
            print(f"\nScenario: {sc['label']}")

        obs_df = load_observations(obs_path)

        # Run detector — receives only observation columns, no metadata
        result_df = det.detect(obs_df)

        # Save results
        results_path = OUTPUT_DIR / sc["results_file"]
        result_df.to_csv(results_path, index=False)
        if verbose:
            print(f"  Results saved -> data/synthetic/{sc['results_file']}")

        # Load metadata for post-hoc plot annotation only
        meta_path = OUTPUT_DIR / sc["meta_file"]
        change_point_month = None
        if meta_path.exists():
            with open(meta_path, encoding="utf-8") as fh:
                meta = json.load(fh)
            change_point_month = meta["ground_truth"].get("change_point_month")

        # Plot
        plot_path = OUTPUT_DIR / sc["plot_file"]
        plot_resistance_proportions(
            result_df=result_df,
            threshold=THRESHOLD,
            title=sc["plot_title"],
            output_path=plot_path,
            change_point_month=change_point_month,
        )

        # Summary stats
        summary = build_summary(sc["label"], result_df, THRESHOLD)
        report_lines.extend(summary)
        if verbose:
            for line in summary:
                print(f"  {line}" if line else "")

    # Write text report
    report_path = OUTPUT_DIR / "detection_summary.txt"
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report_lines))

    if verbose:
        print(f"\nSummary report saved -> data/synthetic/detection_summary.txt")
        print("Experiment complete.")


if __name__ == "__main__":
    run(verbose=True)
