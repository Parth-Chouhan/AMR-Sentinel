"""
experiments/run_evaluation.py
==============================
Rigorous evaluation of the fixed-threshold baseline detector.

Run:
    python experiments/run_evaluation.py

Outputs (written to data/synthetic/):
    evaluation_results.csv          -- Machine-readable per-run metric rows
    evaluation_summary.txt          -- Human-readable report
    evaluation_plot.png             -- Visualisation comparing scenarios

SYNTHETIC DATA NOTICE
---------------------
All data processed by this script is entirely synthetic.
No real patient records, clinical isolates, or identifiable health data
are used or implied.

Scientific caveats
------------------
* The fixed threshold (0.30) is an experimental engineering parameter.
  It has NOT been clinically validated and does NOT represent a
  clinically or epidemiologically meaningful warning level.
* Results from a single synthetic seed are not generalisable.
  This script uses multiple additional seeds to show variability.
* The 12 skipped records per scenario are MCAR missingness introduced by
  the generator at missing_rate=0.05.  With seed=42, the MCAR draw
  produced exactly 12/360 = 3.3% missing rows (within the configured 5%
  rate).  Both scenarios use the same seed → same 12 rows missing.
* "False-alert rate" as used here means the fraction of stable-period
  scored lab-month observations that exceeded the threshold.  It is NOT
  a false-positive rate in a hypothesis-testing sense.
* Sensitivity is computed per laboratory (lab-level change-detection
  event), not per lab-month observation.  Multiple post-shift alerts in
  the same laboratory count as a single detection.
* Parameter tuning must NOT use these evaluation scenarios.  CUSUM and
  other advanced detectors are not implemented in this milestone.

Ground-truth separation
-----------------------
The detector receives only observation columns (lab_id, month, n_tested,
n_resistant, scenario).  Simulation metadata (change_point, delta,
p_baseline) is loaded separately and used ONLY for post-hoc evaluation
and plot annotation — never as detector input.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.detector_threshold import (
    FixedThresholdDetector,
    ThresholdDetectorConfig,
    DISP_SCORED,
    DISP_SKIPPED,
    DISP_INVALID,
)
from src.evaluator import (
    DetectorEvaluator,
    StableEvalResult,
    ShiftEvalResult,
    MultiSeedSummary,
    results_to_dataframe,
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "synthetic"
THRESHOLD = 0.30
DETECTION_WINDOW = 12        # months after change_point counted as "detected"
CHANGE_POINT = 18            # canonical scenario change-point (0-indexed month)
DELTA = 0.15                 # canonical scenario shift magnitude

# Seeds for multi-seed variability analysis
# Canonical seed (42) is the primary evaluation seed.
# Additional seeds are for variability only — threshold is NOT tuned on them.
PRIMARY_SEED = 42
ADDITIONAL_SEEDS = [7, 13, 99, 123]  # 4 additional seeds → 5 total runs

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

DETECTOR_INPUT_COLS = ["lab_id", "month", "n_tested", "n_resistant"]


def _make_detector() -> FixedThresholdDetector:
    cfg = ThresholdDetectorConfig(threshold=THRESHOLD)
    cfg.validate()
    return FixedThresholdDetector(cfg)


def _generate_and_detect_stable(
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Generate stable observations, detect, return (obs, results, metadata)."""
    cfg = GeneratorConfig(
        n_labs=10,
        n_months=36,
        scenario="stable",
        seed=seed,
        alpha_shape=2.0,
        beta_shape=8.0,
        vol_mean=200.0,
        vol_dispersion=5.0,
        missing_rate=0.05,
    )
    gen = SyntheticAMRGenerator(cfg)
    obs_df, metadata = gen.generate()
    # Pass ONLY pure observation columns — no ground truth, no shift month, no scenario label
    det = _make_detector()
    result_df = det.detect(obs_df[DETECTOR_INPUT_COLS])
    return obs_df, result_df, metadata


def _generate_and_detect_shift(
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Generate shift observations, detect, return (obs, results, metadata)."""
    cfg = GeneratorConfig(
        n_labs=10,
        n_months=36,
        scenario="sustained_shift",
        seed=seed,
        alpha_shape=2.0,
        beta_shape=8.0,
        vol_mean=200.0,
        vol_dispersion=5.0,
        missing_rate=0.05,
        change_point=CHANGE_POINT,
        delta=DELTA,
    )
    gen = SyntheticAMRGenerator(cfg)
    obs_df, metadata = gen.generate()
    det = _make_detector()
    result_df = det.detect(obs_df[DETECTOR_INPUT_COLS])
    return obs_df, result_df, metadata


# ---------------------------------------------------------------------------
# Report builder
# ---------------------------------------------------------------------------

def _format_skipped(reasons: dict) -> list[str]:
    if not reasons:
        return ["    (none)"]
    return [f"    {cnt:3d}  {reason}" for reason, cnt in reasons.items()]


def build_stable_section(r: StableEvalResult) -> list[str]:
    lines = [
        f"  Seed                          : {r.seed}",
        f"  Label                         : {r.scenario_label}",
        f"  Total lab-month observations  : {r.n_total_rows}",
        f"  Scored                        : {r.n_scored_rows}  "
        f"(denominator for all lab-month metrics)",
        f"  Skipped (MCAR missing)        : {r.n_skipped_rows}",
        f"  Invalid                       : {r.n_invalid_rows}",
        f"  Coverage fraction             : {r.coverage_fraction:.4f}  "
        f"({r.n_scored_rows}/{r.n_total_rows})",
        f"  Alerts fired                  : {r.n_alerts}",
        f"  False-alert rate [per lab-month, scored obs, no true change] "
        f": {r.false_alert_rate_per_lab_month:.4f}",
        f"    NOTE: 'false-alert rate' here = fraction of stable-period",
        f"    scored observations exceeding threshold.  It is NOT a",
        f"    false-positive rate in a statistical hypothesis-testing sense.",
    ]
    if r.skipped_reasons:
        lines.append("  Skipped/invalid reasons:")
        lines.extend(_format_skipped(r.skipped_reasons))
    return lines


def build_shift_section(r: ShiftEvalResult) -> list[str]:
    delay_str = (
        f"{r.median_detection_delay_months:.1f} months"
        if r.median_detection_delay_months is not None
        else "N/A (no detections)"
    )
    lines = [
        f"  Seed                          : {r.seed}",
        f"  Label                         : {r.scenario_label}",
        f"  Change-point (ground truth)   : month {r.change_point_month}",
        f"  Shift magnitude (ground truth): delta={r.delta:.3f}",
        f"  Detection window              : {r.detection_window_months} months "
        f"[months {r.change_point_month}–"
        f"{r.change_point_month + r.detection_window_months - 1}]",
        "",
        f"  == Coverage ==",
        f"  Total lab-month observations  : {r.n_total_rows}",
        f"  Scored                        : {r.n_scored_rows}",
        f"  Skipped (MCAR missing)        : {r.n_skipped_rows}",
        f"  Invalid                       : {r.n_invalid_rows}",
        f"  Coverage fraction             : {r.coverage_fraction:.4f}  "
        f"({r.n_scored_rows}/{r.n_total_rows})",
        "",
        f"  == Pre-shift period (month < {r.change_point_month}) ==",
        f"  Scored pre-shift observations : {r.n_scored_pre_shift}",
        f"  Alerts pre-shift              : {r.n_alerts_pre_shift}",
        f"  Alert rate pre-shift          : {r.alert_rate_pre_shift:.4f}  "
        f"({r.n_alerts_pre_shift}/{r.n_scored_pre_shift})",
        f"    Note: pre-shift alerts include observations from labs with",
        f"    high baseline resistance (e.g., LAB_02 p~0.39, LAB_09 p~0.38)",
        f"    that may exceed the threshold even without a true shift.",
        "",
        f"  == Post-shift period (month >= {r.change_point_month}) ==",
        f"  Scored post-shift observations: {r.n_scored_post_shift}",
        f"  Alerts post-shift             : {r.n_alerts_post_shift}",
        f"  Alert rate post-shift         : {r.alert_rate_post_shift:.4f}  "
        f"({r.n_alerts_post_shift}/{r.n_scored_post_shift})",
        "",
        f"  == Lab-level change-detection (unit: laboratory) ==",
        f"  Denominator: {r.n_labs} laboratories",
        f"  Labs detecting in window      : {r.n_labs_detecting_in_window}/{r.n_labs}",
        f"  Detection sensitivity (window): {r.detection_sensitivity:.4f}",
        f"    (≥1 alert in detection window per lab / n_labs)",
        f"    CAUTION: a single threshold crossing does NOT confirm a",
        f"    sustained change. The detector has no memory.",
        f"  Missed-in-window rate         : {r.missed_in_window_rate:.4f}  "
        f"({r.n_labs - r.n_labs_detecting_in_window}/{r.n_labs} labs; complement of sensitivity)",
        f"  Labs detecting any post-shift : {r.n_labs_detecting_any_post_shift}/{r.n_labs}",
        f"  Missed-shift rate (full series): {r.missed_shift_rate:.4f}  "
        f"({r.n_labs - r.n_labs_detecting_any_post_shift}/{r.n_labs} labs never alerted post-shift)",
        f"    Note: Missed-in-window ({r.missed_in_window_rate:.2f}) vs. full-series missed ({r.missed_shift_rate:.2f}):",
        f"    Difference represents laboratories alerting late (after window expired but before series end).",
        f"  Median detection delay        : {delay_str}",
        f"    (first post-shift alert month - change_point, across detecting labs)",
        "",
        f"  == Alert burden ==",
        f"  Alerts per lab-month (scored) : {r.alerts_per_lab_month:.4f}",
    ]
    if r.first_alert_months_by_lab:
        lines.append("  First post-shift alert per lab:")
        for lab, m in sorted(r.first_alert_months_by_lab.items()):
            delay_info = f"+{m - r.change_point_month}mo" if m is not None else "never"
            lines.append(
                f"    {lab}: month {m if m is not None else '-'} ({delay_info})"
            )
    if r.skipped_reasons:
        lines.append("  Skipped/invalid reasons:")
        lines.extend(_format_skipped(r.skipped_reasons))
    return lines


# ---------------------------------------------------------------------------
# Visualisation
# ---------------------------------------------------------------------------

def _bar_comparison_plot(
    stable_result: StableEvalResult,
    shift_result: ShiftEvalResult,
    output_path: Path,
) -> None:
    """
    Produce a 2×2 panel comparing stable and shift scenario metrics.

    Panels:
      (0,0) Alert rate over time — stable vs shift (monthly aggregates)
      (0,1) Lab-month disposition breakdown — stable vs shift
      (1,0) Per-lab detection: first post-shift alert month
      (1,1) Multi-seed false-alert rate and sensitivity variability
    """
    pass  # implemented inline below — see _build_eval_plot


def _build_eval_plot(
    stable_result: StableEvalResult,
    shift_result: ShiftEvalResult,
    stable_result_df: pd.DataFrame,
    shift_result_df: pd.DataFrame,
    shift_metadata: dict,
    multiseed_stable_far: MultiSeedSummary,
    multiseed_shift_sens: MultiSeedSummary,
    output_path: Path,
) -> None:
    """
    Build and save a 4-panel evaluation figure.
    """
    change_point = shift_result.change_point_month
    window_end = change_point + shift_result.detection_window_months

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(
        "AMR Sentinel — Fixed-Threshold Detector Evaluation\n"
        "[SYNTHETIC DATA — threshold=0.30 is experimental, not clinically validated]",
        fontsize=11,
        fontweight="bold",
    )

    synthetic_notice = (
        "SYNTHETIC DATA — research prototype — not for clinical use | "
        "threshold is experimental"
    )

    # ----------------------------------------------------------------
    # Panel (0,0): Monthly alert rate — stable vs shift
    # ----------------------------------------------------------------
    ax = axes[0, 0]
    for label, df, color in [
        ("Stable", stable_result_df, "steelblue"),
        ("Sustained shift", shift_result_df, "crimson"),
    ]:
        scored_df = df[df["disposition"] == DISP_SCORED]
        monthly = (
            scored_df.groupby("month")["alert"]
            .agg(["sum", "count"])
            .rename(columns={"sum": "alerts", "count": "scored"})
        )
        monthly["rate"] = monthly["alerts"] / monthly["scored"]
        ax.plot(
            monthly.index,
            monthly["rate"],
            marker="o",
            markersize=4,
            linewidth=1.4,
            label=label,
            color=color,
            alpha=0.85,
        )

    ax.axvline(
        change_point,
        color="purple",
        linestyle=":",
        linewidth=1.4,
        label=f"Ground-truth shift (month {change_point})\n[annotation; not detector input]",
        alpha=0.8,
    )
    ax.axvspan(change_point, window_end, alpha=0.07, color="purple",
               label=f"Detection window [{change_point}–{window_end-1}]")
    ax.axhline(
        THRESHOLD,
        color="darkorange",
        linestyle="--",
        linewidth=1.2,
        label=f"Threshold={THRESHOLD:.2f} (experimental)",
        alpha=0.7,
    )
    ax.set_title("Monthly alert rate (all labs pooled)", fontsize=9, fontweight="bold")
    ax.set_xlabel("Month", fontsize=8)
    ax.set_ylabel("Alert rate (scored obs)", fontsize=8)
    ax.set_ylim(-0.02, 1.05)
    ax.legend(fontsize=6.5, loc="upper left")
    ax.grid(True, alpha=0.25)
    ax.tick_params(labelsize=7)

    # ----------------------------------------------------------------
    # Panel (0,1): Disposition breakdown bar chart
    # ----------------------------------------------------------------
    ax = axes[0, 1]
    categories = ["scored", "skipped", "invalid"]
    col_map = {"scored": "steelblue", "skipped": "grey", "invalid": "orange"}
    x = np.arange(2)
    width = 0.22
    for i, cat in enumerate(categories):
        s_count = (stable_result_df["disposition"] == cat).sum()
        sh_count = (shift_result_df["disposition"] == cat).sum()
        ax.bar(
            x + (i - 1) * width,
            [s_count, sh_count],
            width=width,
            label=cat,
            color=col_map[cat],
            alpha=0.8,
        )
    ax.set_xticks(x)
    ax.set_xticklabels(["Stable", "Sustained shift"], fontsize=8)
    ax.set_ylabel("Lab-month observations", fontsize=8)
    ax.set_title("Observation disposition breakdown", fontsize=9, fontweight="bold")
    ax.legend(fontsize=7)
    ax.tick_params(labelsize=7)
    ax.grid(True, axis="y", alpha=0.25)

    # Annotate with coverage fraction
    for xi, cov in enumerate([
        stable_result.coverage_fraction,
        shift_result.coverage_fraction,
    ]):
        ax.text(xi, ax.get_ylim()[1] * 0.92, f"cov={cov:.3f}",
                ha="center", fontsize=7, color="darkgreen")

    # ----------------------------------------------------------------
    # Panel (1,0): Per-lab first-alert delay (shift scenario)
    # ----------------------------------------------------------------
    ax = axes[1, 0]
    labs = sorted(shift_result.first_alert_months_by_lab.keys())
    heights = []
    colors_bar = []
    for lab in labs:
        m = shift_result.first_alert_months_by_lab[lab]
        if m is None:
            heights.append(0)
            colors_bar.append("lightgrey")
        else:
            delay = m - change_point
            heights.append(delay)
            colors_bar.append("crimson" if m < window_end else "salmon")

    x_pos = np.arange(len(labs))
    bars = ax.bar(x_pos, heights, color=colors_bar, alpha=0.85, edgecolor="white")
    ax.axhline(
        shift_result.detection_window_months,
        color="purple",
        linestyle=":",
        linewidth=1.2,
        label=f"Window boundary ({shift_result.detection_window_months}mo)",
    )
    ax.set_xticks(x_pos)
    ax.set_xticklabels([l.replace("LAB_", "L") for l in labs],
                       rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("Detection delay (months after shift)", fontsize=8)
    ax.set_title(
        f"Per-lab first post-shift alert delay\n"
        f"(grey = never detected; red = within {shift_result.detection_window_months}mo window)",
        fontsize=8,
        fontweight="bold",
    )
    ax.legend(fontsize=7)
    ax.tick_params(labelsize=7)
    ax.grid(True, axis="y", alpha=0.25)

    # Annotate missed labs
    n_missed = sum(1 for m in shift_result.first_alert_months_by_lab.values() if m is None)
    ax.text(
        0.02, 0.96, f"Missed: {n_missed}/{len(labs)} labs",
        transform=ax.transAxes, fontsize=7.5, color="dimgrey",
        va="top",
    )

    # ----------------------------------------------------------------
    # Panel (1,1): Multi-seed variability
    # ----------------------------------------------------------------
    ax = axes[1, 1]
    metrics = [multiseed_stable_far, multiseed_shift_sens]
    labels_ms = ["False-alert rate\n(stable)", "Detection sensitivity\n(shift)"]
    x_pos_ms = np.arange(len(metrics))

    for xi, (ms, lbl) in enumerate(zip(metrics, labels_ms)):
        color_ms = "steelblue" if xi == 0 else "crimson"
        # Scatter all seed values
        ax.scatter(
            [xi] * ms.n_runs,
            ms.values,
            color=color_ms,
            alpha=0.65,
            s=50,
            zorder=5,
            label=f"Individual seeds (n={ms.n_runs})",
        )
        # Mean ± std error bar
        ax.errorbar(
            xi,
            ms.mean,
            yerr=ms.std if not np.isnan(ms.std) else 0,
            fmt="D",
            color="black",
            markersize=6,
            capsize=5,
            linewidth=1.4,
            zorder=6,
            label="Mean ± std" if xi == 0 else None,
        )
        ax.text(xi, ms.mean + (ms.std if not np.isnan(ms.std) else 0) + 0.02,
                f"μ={ms.mean:.3f}\nσ={ms.std:.3f}",
                ha="center", fontsize=6.5, color="black")

    ax.set_xticks(x_pos_ms)
    ax.set_xticklabels(labels_ms, fontsize=8)
    ax.set_ylabel("Metric value", fontsize=8)
    ax.set_ylim(-0.05, 1.15)
    ax.set_title(
        f"Multi-seed variability (n={multiseed_stable_far.n_runs} seeds)\n"
        "Threshold NOT tuned on these seeds",
        fontsize=8,
        fontweight="bold",
    )
    ax.legend(fontsize=6.5, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)
    ax.tick_params(labelsize=7)

    fig.text(
        0.5, -0.01,
        synthetic_notice,
        ha="center", fontsize=7, color="dimgray", style="italic",
    )

    plt.tight_layout()
    fig.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"  Evaluation plot saved -> {output_path.relative_to(PROJECT_ROOT)}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(verbose: bool = True) -> None:
    evaluator = DetectorEvaluator(detection_window_months=DETECTION_WINDOW)
    all_seeds = [PRIMARY_SEED] + ADDITIONAL_SEEDS

    # ----------------------------------------------------------------
    # 1. Run primary seed (canonical evaluation from saved outputs)
    # ----------------------------------------------------------------
    if verbose:
        print(f"\n=== Primary seed: {PRIMARY_SEED} ===")

    stable_results_path = OUTPUT_DIR / "detection_results_stable.csv"
    stable_meta_path = OUTPUT_DIR / "metadata_stable.json"
    if stable_results_path.exists() and stable_meta_path.exists():
        if verbose:
            print("  Loading saved stable results from data/synthetic/...")
        stable_result_df = pd.read_csv(stable_results_path)
        with open(stable_meta_path, encoding="utf-8") as fh:
            stable_meta = json.load(fh)
    else:
        _, stable_result_df, stable_meta = _generate_and_detect_stable(PRIMARY_SEED)

    shift_results_path = OUTPUT_DIR / "detection_results_shift.csv"
    shift_meta_path = OUTPUT_DIR / "metadata_shift.json"
    if shift_results_path.exists() and shift_meta_path.exists():
        if verbose:
            print("  Loading saved shift results from data/synthetic/...")
        shift_result_df = pd.read_csv(shift_results_path)
        with open(shift_meta_path, encoding="utf-8") as fh:
            shift_meta = json.load(fh)
    else:
        _, shift_result_df, shift_meta = _generate_and_detect_shift(PRIMARY_SEED)

    stable_eval = evaluator.evaluate_stable(
        stable_result_df, stable_meta,
        scenario_label=f"stable_seed{PRIMARY_SEED}",
        seed=PRIMARY_SEED,
    )
    shift_eval = evaluator.evaluate_shift(
        shift_result_df, shift_meta,
        scenario_label=f"shift_seed{PRIMARY_SEED}",
        seed=PRIMARY_SEED,
    )

    if verbose:
        print(f"  Stable: {stable_eval.n_scored_rows} scored, "
              f"{stable_eval.n_alerts} alerts, "
              f"FAR={stable_eval.false_alert_rate_per_lab_month:.4f}")
        print(f"  Shift (Canonical cp={shift_eval.change_point_month}): {shift_eval.n_scored_rows} scored, "
              f"sensitivity={shift_eval.detection_sensitivity:.4f}, "
              f"missed={shift_eval.missed_shift_rate:.4f}, "
              f"delay={shift_eval.median_detection_delay_months}mo")

    # ----------------------------------------------------------------
    # 1b. Sustained-shift scenario with simulated change around month 24
    # ----------------------------------------------------------------
    cfg_shift24 = GeneratorConfig(
        n_labs=10,
        n_months=36,
        scenario="sustained_shift",
        seed=PRIMARY_SEED,
        alpha_shape=2.0,
        beta_shape=8.0,
        vol_mean=200.0,
        vol_dispersion=5.0,
        missing_rate=0.05,
        change_point=24,
        delta=DELTA,
    )
    gen_shift24 = SyntheticAMRGenerator(cfg_shift24)
    obs_shift24, meta_shift24 = gen_shift24.generate()
    det = _make_detector()
    result_shift24 = det.detect(obs_shift24[DETECTOR_INPUT_COLS])
    shift24_eval = evaluator.evaluate_shift(
        result_shift24, meta_shift24,
        scenario_label=f"shift_month24_seed{PRIMARY_SEED}",
        seed=PRIMARY_SEED,
    )
    if verbose:
        print(f"  Shift (Month 24): {shift24_eval.n_scored_rows} scored, "
              f"sensitivity={shift24_eval.detection_sensitivity:.4f}, "
              f"missed={shift24_eval.missed_shift_rate:.4f}, "
              f"delay={shift24_eval.median_detection_delay_months}mo")

    # ----------------------------------------------------------------
    # 2. Multi-seed variability
    # ----------------------------------------------------------------
    if verbose:
        print(f"\n=== Multi-seed variability (seeds: {all_seeds}) ===")

    stable_far_values: list[float] = []
    shift_sens_values: list[float] = []
    shift_missed_values: list[float] = []
    shift_delay_values: list[float] = []
    seeds_with_delay: list[int] = []
    csv_rows: list[dict] = []

    # Include the month-24 evaluation in CSV
    csv_rows.append(evaluator.shift_result_to_row(shift24_eval))

    for seed in all_seeds:
        _, s_df, s_meta = _generate_and_detect_stable(seed)
        _, sh_df, sh_meta = _generate_and_detect_shift(seed)

        s_eval = evaluator.evaluate_stable(
            s_df, s_meta,
            scenario_label=f"stable_seed{seed}",
            seed=seed,
        )
        sh_eval = evaluator.evaluate_shift(
            sh_df, sh_meta,
            scenario_label=f"shift_seed{seed}",
            seed=seed,
        )

        stable_far_values.append(s_eval.false_alert_rate_per_lab_month)
        shift_sens_values.append(sh_eval.detection_sensitivity)
        shift_missed_values.append(sh_eval.missed_shift_rate)
        if sh_eval.median_detection_delay_months is not None:
            shift_delay_values.append(sh_eval.median_detection_delay_months)
            seeds_with_delay.append(seed)

        csv_rows.append(evaluator.stable_result_to_row(s_eval))
        csv_rows.append(evaluator.shift_result_to_row(sh_eval))

        if verbose:
            print(
                f"  seed={seed:4d}  stable_FAR={s_eval.false_alert_rate_per_lab_month:.4f}  "
                f"shift_sens={sh_eval.detection_sensitivity:.4f}  "
                f"shift_missed={sh_eval.missed_shift_rate:.4f}  "
                f"delay={sh_eval.median_detection_delay_months}"
            )

    # ----------------------------------------------------------------
    # 3. Build variability summaries
    # ----------------------------------------------------------------
    ms_stable_far = evaluator.summarise_variability(
        "false_alert_rate_per_lab_month", all_seeds, stable_far_values
    )
    ms_shift_sens = evaluator.summarise_variability(
        "detection_sensitivity", all_seeds, shift_sens_values
    )
    ms_shift_missed = evaluator.summarise_variability(
        "missed_shift_rate", all_seeds, shift_missed_values
    )
    ms_shift_delay = evaluator.summarise_variability(
        "median_detection_delay_months",
        seeds_with_delay,
        shift_delay_values,
    ) if shift_delay_values else None

    # ----------------------------------------------------------------
    # 4. Save CSV
    # ----------------------------------------------------------------
    eval_df = results_to_dataframe(csv_rows)
    csv_path = OUTPUT_DIR / "evaluation_results.csv"
    eval_df.to_csv(csv_path, index=False)
    if verbose:
        print(f"\n  Evaluation CSV saved -> {csv_path.relative_to(PROJECT_ROOT)}")

    # ----------------------------------------------------------------
    # 5. Build and save text report
    # ----------------------------------------------------------------
    report_lines = [
        "AMR Sentinel — Fixed-Threshold Detector Evaluation Report",
        "=" * 60,
        "SYNTHETIC DATA NOTICE: all records are programmatically generated.",
        "No real patient data is used.",
        "",
        "SCIENTIFIC DISCLAIMERS",
        "-" * 40,
        "* Threshold (0.30) is an experimental engineering parameter,",
        "  NOT a clinically validated warning level.",
        "* 'False-alert rate' = fraction of stable-period SCORED lab-month",
        "  observations exceeding the threshold.  NOT a false-positive rate",
        "  in a statistical hypothesis-testing sense.",
        "* Detection sensitivity is assessed at the laboratory level, not",
        "  the lab-month level.  One detection event per lab per shift.",
        "* A single threshold crossing does NOT confirm sustained AMR change.",
        "* All results are from SYNTHETIC data and do not demonstrate",
        "  clinical effectiveness.",
        "",
        "SKIPPED RECORDS EXPLANATION",
        "-" * 40,
        f"Both scenarios use master seed={PRIMARY_SEED} and missing_rate=0.05.",
        "The MCAR mechanism is seeded independently (seed_missing derived from",
        "seed=42).  With 360 rows, expected missing ~ 0.05*360=18; the random",
        f"draw produced exactly 12 missing rows in both scenarios.",
        "Both scenarios share the same missing-row seed, so the same 12",
        "(lab, month) pairs are missing in both:",
        "  LAB_02×7, LAB_02×18, LAB_03×28, LAB_03×33, LAB_04×10,",
        "  LAB_05×0, LAB_05×10, LAB_07×33, LAB_08×12, LAB_08×26,",
        "  LAB_09×7, LAB_09×16.",
        "These are NOT artificially introduced; they result from MCAR draws.",
        "Note: LAB_02×18 is month 18, the change-point; its missingness",
        "  reduces post-shift scored observations for LAB_02 by 1.",
        "",
        "METRIC DEFINITIONS",
        "-" * 40,
        "All denominators are stated explicitly.",
        "",
        "  false_alert_rate_per_lab_month",
        "    = n_alerts_stable_period / n_scored_stable_period_obs",
        "    Denominator: scored lab-month observations with no true change.",
        "    NOT a hypothesis-test false-positive rate.",
        "",
        "  detection_sensitivity",
        "    = n_labs_with_≥1_alert_in_window / n_labs",
        "    Denominator: n_labs (lab-level, not lab-month).",
        f"    Window: [{CHANGE_POINT}, {CHANGE_POINT + DETECTION_WINDOW - 1}] inclusive.",
        "",
        "  missed_shift_rate",
        "    = n_labs_with_0_post_shift_alerts / n_labs",
        "    Post-shift = any month >= change_point, entire series.",
        "",
        "  median_detection_delay_months",
        "    = median(first_alert_month - change_point)",
        "    across labs that produced ≥1 post-shift alert.",
        "    Unit: months.",
        "",
        "  alerts_per_lab_month",
        "    = total_alerts / n_scored_rows (all observations).",
        "",
        "  coverage_fraction",
        "    = n_scored_rows / n_total_rows.",
        "",
        "=" * 60,
        f"PRIMARY SEED RESULTS (seed={PRIMARY_SEED})",
        "=" * 60,
        "",
        "--- STABLE SCENARIO ---",
    ]
    report_lines.extend(build_stable_section(stable_eval))
    report_lines.extend([
        "",
        "--- SUSTAINED SHIFT SCENARIO (CANONICAL SAVED OUTPUT: CHANGE-POINT MONTH 18) ---",
    ])
    report_lines.extend(build_shift_section(shift_eval))
    report_lines.extend([
        "",
        "--- SUSTAINED SHIFT SCENARIO (SIMULATED CHANGE AT MONTH 24) ---",
    ])
    report_lines.extend(build_shift_section(shift24_eval))

    report_lines.extend([
        "",
        "=" * 60,
        f"MULTI-SEED VARIABILITY (n={len(all_seeds)} seeds: {all_seeds})",
        "Threshold was NOT tuned on these seeds.",
        "=" * 60,
        "",
        f"  false_alert_rate_per_lab_month (stable scenario)",
        f"    Mean : {ms_stable_far.mean:.4f}",
        f"    Std  : {ms_stable_far.std:.4f}",
        f"    Min  : {ms_stable_far.min:.4f}",
        f"    Max  : {ms_stable_far.max:.4f}",
        f"    Per-seed: " + ", ".join(
            f"{s}→{v:.4f}" for s, v in zip(ms_stable_far.seeds, ms_stable_far.values)
        ),
        "",
        f"  detection_sensitivity (shift scenario, window={DETECTION_WINDOW}mo)",
        f"    Mean : {ms_shift_sens.mean:.4f}",
        f"    Std  : {ms_shift_sens.std:.4f}",
        f"    Min  : {ms_shift_sens.min:.4f}",
        f"    Max  : {ms_shift_sens.max:.4f}",
        f"    Per-seed: " + ", ".join(
            f"{s}→{v:.4f}" for s, v in zip(ms_shift_sens.seeds, ms_shift_sens.values)
        ),
        "",
        f"  missed_shift_rate (shift scenario)",
        f"    Mean : {ms_shift_missed.mean:.4f}",
        f"    Std  : {ms_shift_missed.std:.4f}",
        f"    Min  : {ms_shift_missed.min:.4f}",
        f"    Max  : {ms_shift_missed.max:.4f}",
        f"    Per-seed: " + ", ".join(
            f"{s}→{v:.4f}" for s, v in zip(ms_shift_missed.seeds, ms_shift_missed.values)
        ),
        "",
    ])

    if ms_shift_delay is not None and len(ms_shift_delay.values) > 0:
        report_lines.extend([
            f"  median_detection_delay_months (seeds with ≥1 detection)",
            f"    Mean : {ms_shift_delay.mean:.2f}",
            f"    Std  : {ms_shift_delay.std:.2f}",
            f"    Min  : {ms_shift_delay.min:.2f}",
            f"    Max  : {ms_shift_delay.max:.2f}",
            "",
        ])

    report_lines.extend([
        "=" * 60,
        "UNRESOLVED LIMITATIONS",
        "=" * 60,
        "1. Missingness is MCAR; real AMR data often exhibits MNAR patterns.",
        "2. The shift is instantaneous and uniform across all labs.",
        "   Real shifts may be gradual, partial, or lab-specific.",
        "3. With only 10 labs and 36 months, metric variance is high.",
        "4. The threshold (0.30) was not calibrated against any clinical",
        "   outcome.  False-alert rates above 20% in stable scenarios",
        "   indicate the threshold is poorly placed for these data.",
        "5. Labs with high baseline resistance (LAB_02, LAB_03, LAB_05,",
        "   LAB_09) generate pre-shift alerts; sensitivity figures are",
        "   inflated by structural threshold proximity, not true shift",
        "   detection.",
        "6. A single threshold crossing is not a confirmed detection.",
        "   Change-point confirmation requires methods with memory (e.g.",
        "   CUSUM), which will be implemented in a subsequent milestone.",
        "7. Results from 5 seeds do not constitute a power analysis.",
        "   Variability across seeds reflects simulation stochasticity",
        "   and is not a substitute for a proper operating characteristics",
        "   analysis.",
        "",
    ])

    report_path = OUTPUT_DIR / "evaluation_summary.txt"
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report_lines))
    if verbose:
        print(f"  Evaluation report saved -> {report_path.relative_to(PROJECT_ROOT)}")

    # ----------------------------------------------------------------
    # 6. Build and save plot
    # ----------------------------------------------------------------
    plot_path = OUTPUT_DIR / "evaluation_plot.png"
    _build_eval_plot(
        stable_result=stable_eval,
        shift_result=shift_eval,
        stable_result_df=stable_result_df,
        shift_result_df=shift_result_df,
        shift_metadata=shift_meta,
        multiseed_stable_far=ms_stable_far,
        multiseed_shift_sens=ms_shift_sens,
        output_path=plot_path,
    )

    if verbose:
        print("\nEvaluation complete.")
        print(f"  Outputs in: {OUTPUT_DIR.relative_to(PROJECT_ROOT)}")
        print(f"    evaluation_results.csv")
        print(f"    evaluation_summary.txt")
        print(f"    evaluation_plot.png")


if __name__ == "__main__":
    run(verbose=True)
