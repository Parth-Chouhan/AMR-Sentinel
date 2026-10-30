"""
src/integrated_evaluator.py
===========================
Unified Evaluation Engine for AMR Sentinel (Milestone 6).

ALL DATA PRODUCED OR PROCESSED BY THIS MODULE IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied. This module is for research evaluation only.

Purpose
-------
Performs rigorous, post-hoc statistical evaluation of AMR Sentinel surveillance
strategies against simulation ground truth. Compares four strategies on identical
paired datasets:
- Strategy A: Fixed-Threshold Detector
- Strategy B: Unscreened CUSUM (legacy internal calibration)
- Strategy C: Integrity-Gated CUSUM (only ACCEPTED baselines monitored)
- Strategy D: Integrity-Gated CUSUM with Review Override (research override)

Evaluates:
1. Baseline Integrity & Estimation Performance (bias, MAE, RMSE, Wilson coverage)
2. Shift Detection Performance (sensitivity in-window, any post-shift, delay, missed rate)
3. Surveillance Coverage & Operational Trade-offs (% labs monitored, % months scored)
4. False Alarms & Alarm Episodes (distinguishing observation-level alerts from episodes)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.baseline_estimator import BaselineResult, BaselineStatus
from src.detector_cusum import DISP_INVALID, DISP_SCORED, DISP_SKIPPED
from src.integrated_pipeline import (
    ALL_STRATEGIES,
    PipelineRunResult,
    STRATEGY_FIXED_THRESHOLD,
    STRATEGY_INTEGRITY_GATED_CUSUM,
    STRATEGY_REVIEW_OVERRIDE_CUSUM,
    STRATEGY_UNSCREENED_CUSUM,
)


# ---------------------------------------------------------------------------
# Structured Evaluation Result Classes
# ---------------------------------------------------------------------------


@dataclass
class BaselineEvaluationMetrics:
    """Statistical metrics assessing historical baseline calibration."""

    scenario: str
    seed: int
    n_labs: int
    n_accepted: int
    n_review: int
    n_rejected: int
    acceptance_rate: float
    review_rate: float
    rejection_rate: float
    mean_bias: float
    mean_mae: float
    rmse: float
    ci_coverage_pct: float
    false_review_rate: float = 0.0
    contaminated_acceptance_rate: float = 0.0

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "seed": self.seed,
            "n_labs": self.n_labs,
            "n_accepted": self.n_accepted,
            "n_review": self.n_review,
            "n_rejected": self.n_rejected,
            "acceptance_rate": round(self.acceptance_rate, 4),
            "review_rate": round(self.review_rate, 4),
            "rejection_rate": round(self.rejection_rate, 4),
            "mean_bias": round(self.mean_bias, 6) if not np.isnan(self.mean_bias) else None,
            "mean_mae": round(self.mean_mae, 6) if not np.isnan(self.mean_mae) else None,
            "rmse": round(self.rmse, 6) if not np.isnan(self.rmse) else None,
            "ci_coverage_pct": round(self.ci_coverage_pct, 2) if not np.isnan(self.ci_coverage_pct) else None,
            "false_review_rate": round(self.false_review_rate, 4),
            "contaminated_acceptance_rate": round(self.contaminated_acceptance_rate, 4),
        }


@dataclass
class StrategyEvaluationMetrics:
    """Comprehensive performance metrics for a specific surveillance strategy."""

    strategy: str
    scenario: str
    seed: int
    # Coverage metrics
    n_labs_total: int
    n_labs_monitored: int
    pct_labs_monitored: float
    n_monitoring_rows_total: int
    n_monitoring_rows_scored: int
    pct_monitoring_rows_scored: float
    # Alert metrics
    total_alerts: int
    alerts_per_lab_month: float
    stable_alerts_count: int
    stable_scored_rows: int
    stable_false_alert_rate_obs: float
    stable_false_alarm_episodes: int
    false_alarm_episodes_per_lab: float
    # Detection metrics (for shift scenarios)
    is_shift_scenario: bool
    change_point_month: Optional[int]
    delta: Optional[float]
    detection_window_months: int
    n_labs_detecting_in_window: int
    detection_sensitivity_in_window: float
    n_labs_detecting_any_post: int
    detection_sensitivity_any_post: float
    missed_shift_rate: float
    median_detection_delay_months: Optional[float]
    mean_detection_delay_months: Optional[float]
    # Operational timing
    runtime_seconds: float

    def to_dict(self) -> dict:
        return {
            "strategy": self.strategy,
            "scenario": self.scenario,
            "seed": self.seed,
            "n_labs_total": self.n_labs_total,
            "n_labs_monitored": self.n_labs_monitored,
            "pct_labs_monitored": round(self.pct_labs_monitored, 4),
            "n_monitoring_rows_total": self.n_monitoring_rows_total,
            "n_monitoring_rows_scored": self.n_monitoring_rows_scored,
            "pct_monitoring_rows_scored": round(self.pct_monitoring_rows_scored, 4),
            "total_alerts": self.total_alerts,
            "alerts_per_lab_month": round(self.alerts_per_lab_month, 6) if not np.isnan(self.alerts_per_lab_month) else None,
            "stable_alerts_count": self.stable_alerts_count,
            "stable_scored_rows": self.stable_scored_rows,
            "stable_false_alert_rate_obs": round(self.stable_false_alert_rate_obs, 6) if not np.isnan(self.stable_false_alert_rate_obs) else None,
            "stable_false_alarm_episodes": self.stable_false_alarm_episodes,
            "false_alarm_episodes_per_lab": round(self.false_alarm_episodes_per_lab, 4) if not np.isnan(self.false_alarm_episodes_per_lab) else None,
            "is_shift_scenario": self.is_shift_scenario,
            "change_point_month": self.change_point_month,
            "delta": self.delta,
            "detection_window_months": self.detection_window_months,
            "n_labs_detecting_in_window": self.n_labs_detecting_in_window,
            "detection_sensitivity_in_window": round(self.detection_sensitivity_in_window, 4) if not np.isnan(self.detection_sensitivity_in_window) else None,
            "n_labs_detecting_any_post": self.n_labs_detecting_any_post,
            "detection_sensitivity_any_post": round(self.detection_sensitivity_any_post, 4) if not np.isnan(self.detection_sensitivity_any_post) else None,
            "missed_shift_rate": round(self.missed_shift_rate, 4) if not np.isnan(self.missed_shift_rate) else None,
            "median_detection_delay_months": self.median_detection_delay_months,
            "mean_detection_delay_months": round(self.mean_detection_delay_months, 3) if self.mean_detection_delay_months is not None else None,
            "runtime_seconds": round(self.runtime_seconds, 6),
        }


# ---------------------------------------------------------------------------
# Integrated Evaluator Engine
# ---------------------------------------------------------------------------


class IntegratedEvaluator:
    """
    Evaluates PipelineRunResult outputs against simulation ground truth.

    Computes paired performance metrics across all strategies with strict
    mathematical definitions and explicit denominators.
    """

    def __init__(
        self,
        calibration_months: int = 12,
        detection_window_months: int = 12,
    ) -> None:
        self.calibration_months = calibration_months
        self.detection_window_months = detection_window_months

    def evaluate_run(
        self,
        pipeline_result: PipelineRunResult,
        metadata: dict,
        scenario_name: str,
        seed: int,
    ) -> Tuple[BaselineEvaluationMetrics, Dict[str, StrategyEvaluationMetrics]]:
        """
        Evaluate a single pipeline run against simulation ground truth.

        Parameters
        ----------
        pipeline_result : PipelineRunResult
            Output from IntegratedSurveillancePipeline.run().
        metadata : dict
            Ground truth metadata generated by SyntheticAMRGenerator or stress generators.
        scenario_name : str
            Scenario identifier.
        seed : int
            Simulation random seed.

        Returns
        -------
        Tuple[BaselineEvaluationMetrics, Dict[str, StrategyEvaluationMetrics]]
            Baseline metrics and strategy metrics mapping strategy name -> metrics.
        """
        # Ground truth extraction
        gt = metadata.get("ground_truth", {})
        p_baseline_gt = gt.get("p_baseline_per_lab") or gt.get("p_baseline") or {}
        change_point = gt.get("change_point_month")
        delta = gt.get("delta")
        is_shift = bool(change_point is not None and change_point >= self.calibration_months)
        is_calib_contaminated = bool(gt.get("contamination_scenario", False) or (change_point is not None and change_point < self.calibration_months))

        # ------------------------------------------------------------------
        # 1. Baseline Integrity & Estimation Evaluation
        # ------------------------------------------------------------------
        baseline_metrics = self._evaluate_baselines(
            baseline_results=pipeline_result.baseline_results,
            p_baseline_gt=p_baseline_gt,
            scenario_name=scenario_name,
            seed=seed,
            is_calib_contaminated=is_calib_contaminated,
        )

        # ------------------------------------------------------------------
        # 2. Strategy-Specific Evaluation
        # ------------------------------------------------------------------
        strategy_metrics: Dict[str, StrategyEvaluationMetrics] = {}
        for strat_name, df_out in pipeline_result.strategy_outputs.items():
            strat_runtime = pipeline_result.operational_metrics.get("timing_seconds", {}).get(
                strat_name, 0.0
            )
            s_met = self._evaluate_strategy(
                strategy_name=strat_name,
                df_out=df_out,
                scenario_name=scenario_name,
                seed=seed,
                change_point=change_point,
                delta=delta,
                is_shift=is_shift,
                is_calib_contaminated=is_calib_contaminated,
                runtime_seconds=strat_runtime,
            )
            strategy_metrics[strat_name] = s_met

        return baseline_metrics, strategy_metrics

    # ------------------------------------------------------------------
    # Internal Baseline Evaluation
    # ------------------------------------------------------------------

    def _evaluate_baselines(
        self,
        baseline_results: Dict[str, BaselineResult],
        p_baseline_gt: Dict[str, float],
        scenario_name: str,
        seed: int,
        is_calib_contaminated: bool,
    ) -> BaselineEvaluationMetrics:
        n_labs = len(baseline_results)
        n_acc = sum(1 for r in baseline_results.values() if r.integrity_status == BaselineStatus.ACCEPTED)
        n_rev = sum(1 for r in baseline_results.values() if r.integrity_status == BaselineStatus.REVIEW)
        n_rej = sum(1 for r in baseline_results.values() if r.integrity_status == BaselineStatus.REJECTED)

        acc_rate = n_acc / float(n_labs) if n_labs > 0 else 0.0
        rev_rate = n_rev / float(n_labs) if n_labs > 0 else 0.0
        rej_rate = n_rej / float(n_labs) if n_labs > 0 else 0.0

        errors: List[float] = []
        abs_errors: List[float] = []
        sq_errors: List[float] = []
        covered_count = 0
        total_evaluable = 0

        for lab_id, b_res in baseline_results.items():
            if lab_id in p_baseline_gt:
                p_true = float(p_baseline_gt[lab_id])
                p_est = b_res.baseline_probability
                ci = b_res.confidence_interval

                if p_est is not None and not np.isnan(p_est):
                    err = p_est - p_true
                    errors.append(err)
                    abs_errors.append(abs(err))
                    sq_errors.append(err ** 2)
                    total_evaluable += 1
                    if ci is not None:
                        if ci.ci_lower <= p_true <= ci.ci_upper:
                            covered_count += 1

        mean_bias = float(np.mean(errors)) if errors else float("nan")
        mean_mae = float(np.mean(abs_errors)) if abs_errors else float("nan")
        rmse = float(np.sqrt(np.mean(sq_errors))) if sq_errors else float("nan")
        ci_cov = (covered_count / float(total_evaluable) * 100.0) if total_evaluable > 0 else float("nan")

        # Contaminated vs stable baseline acceptance
        contaminated_acc = acc_rate if is_calib_contaminated else 0.0
        false_rev = rev_rate if (not is_calib_contaminated and "stable" in scenario_name.lower()) else 0.0

        return BaselineEvaluationMetrics(
            scenario=scenario_name,
            seed=seed,
            n_labs=n_labs,
            n_accepted=n_acc,
            n_review=n_rev,
            n_rejected=n_rej,
            acceptance_rate=acc_rate,
            review_rate=rev_rate,
            rejection_rate=rej_rate,
            mean_bias=mean_bias,
            mean_mae=mean_mae,
            rmse=rmse,
            ci_coverage_pct=ci_cov,
            false_review_rate=false_rev,
            contaminated_acceptance_rate=contaminated_acc,
        )

    # ------------------------------------------------------------------
    # Internal Strategy Evaluation
    # ------------------------------------------------------------------

    def _evaluate_strategy(
        self,
        strategy_name: str,
        df_out: pd.DataFrame,
        scenario_name: str,
        seed: int,
        change_point: Optional[int],
        delta: Optional[float],
        is_shift: bool,
        is_calib_contaminated: bool,
        runtime_seconds: float,
    ) -> StrategyEvaluationMetrics:
        labs = sorted(df_out["lab_id"].unique())
        n_labs_total = len(labs)

        # Monitoring window: month >= calibration_months
        mon_rows = df_out[df_out["month"] >= self.calibration_months]
        n_mon_rows_total = len(mon_rows)
        n_mon_rows_scored = int((mon_rows["disposition"] == DISP_SCORED).sum())
        pct_mon_rows_scored = (
            n_mon_rows_scored / float(n_mon_rows_total) if n_mon_rows_total > 0 else 0.0
        )

        # Count laboratories with active monitoring
        labs_monitored = 0
        for lab in labs:
            lab_mon = mon_rows[mon_rows["lab_id"] == lab]
            if (lab_mon["disposition"] == DISP_SCORED).any():
                labs_monitored += 1
        pct_labs_monitored = labs_monitored / float(n_labs_total) if n_labs_total > 0 else 0.0

        # All-period alerts
        all_scored = df_out[df_out["disposition"] == DISP_SCORED]
        total_alerts = int(all_scored["alert"].sum())
        n_all_scored = len(all_scored)
        alerts_per_lab_month = total_alerts / float(n_all_scored) if n_all_scored > 0 else float("nan")

        # Stable-period false alarms & episodes
        # If scenario has a monitoring shift at t*, stable period is month < t*.
        # If scenario is completely stable, stable period is all months.
        # If scenario has calibration contamination, stable period before contamination is month < change_point.
        if is_shift:
            stable_rows = all_scored[all_scored["month"] < change_point]
        elif is_calib_contaminated and change_point is not None:
            stable_rows = all_scored[all_scored["month"] < change_point]
        else:
            stable_rows = all_scored

        stable_alerts_count = int(stable_rows["alert"].sum())
        n_stable_scored = len(stable_rows)
        stable_far_obs = (
            stable_alerts_count / float(n_stable_scored) if n_stable_scored > 0 else float("nan")
        )

        # False alarm episodes: count of transitions into alert state per laboratory
        stable_episodes = 0
        for lab in labs:
            lab_stable = stable_rows[stable_rows["lab_id"] == lab].sort_values("month")
            prev_alert = False
            for _, r in lab_stable.iterrows():
                curr_alert = bool(r["alert"])
                if curr_alert and not prev_alert:
                    stable_episodes += 1
                prev_alert = curr_alert

        episodes_per_lab = stable_episodes / float(n_labs_total) if n_labs_total > 0 else 0.0

        # Detection metrics for monitoring shift scenarios
        if is_shift and change_point is not None:
            window_end = change_point + self.detection_window_months
            labs_in_window = 0
            labs_any_post = 0
            delays: List[float] = []

            for lab in labs:
                lab_post = all_scored[
                    (all_scored["lab_id"] == lab) & (all_scored["month"] >= change_point)
                ].sort_values("month")
                lab_alerts = lab_post[lab_post["alert"] == True]

                if not lab_alerts.empty:
                    first_m = int(lab_alerts.iloc[0]["month"])
                    labs_any_post += 1
                    delays.append(float(first_m - change_point))
                    if first_m < window_end:
                        labs_in_window += 1

            sens_window = labs_in_window / float(n_labs_total) if n_labs_total > 0 else 0.0
            sens_any = labs_any_post / float(n_labs_total) if n_labs_total > 0 else 0.0
            missed_rate = (n_labs_total - labs_any_post) / float(n_labs_total) if n_labs_total > 0 else 0.0
            med_delay = float(np.median(delays)) if delays else None
            mean_delay = float(np.mean(delays)) if delays else None
        else:
            labs_in_window = 0
            sens_window = float("nan")
            labs_any_post = 0
            sens_any = float("nan")
            missed_rate = float("nan")
            med_delay = None
            mean_delay = None

        return StrategyEvaluationMetrics(
            strategy=strategy_name,
            scenario=scenario_name,
            seed=seed,
            n_labs_total=n_labs_total,
            n_labs_monitored=labs_monitored,
            pct_labs_monitored=pct_labs_monitored,
            n_monitoring_rows_total=n_mon_rows_total,
            n_monitoring_rows_scored=n_mon_rows_scored,
            pct_monitoring_rows_scored=pct_mon_rows_scored,
            total_alerts=total_alerts,
            alerts_per_lab_month=alerts_per_lab_month,
            stable_alerts_count=stable_alerts_count,
            stable_scored_rows=n_stable_scored,
            stable_false_alert_rate_obs=stable_far_obs,
            stable_false_alarm_episodes=stable_episodes,
            false_alarm_episodes_per_lab=episodes_per_lab,
            is_shift_scenario=is_shift,
            change_point_month=change_point,
            delta=delta,
            detection_window_months=self.detection_window_months,
            n_labs_detecting_in_window=labs_in_window,
            detection_sensitivity_in_window=sens_window,
            n_labs_detecting_any_post=labs_any_post,
            detection_sensitivity_any_post=sens_any,
            missed_shift_rate=missed_rate,
            median_detection_delay_months=med_delay,
            mean_detection_delay_months=mean_delay,
            runtime_seconds=runtime_seconds,
        )


# ---------------------------------------------------------------------------
# Aggregation & Uncertainty Calculation Utilities
# ---------------------------------------------------------------------------


def calculate_uncertainty_summary(values: List[float]) -> Dict[str, float]:
    """
    Calculate mean, standard deviation, median, IQR, and 95% bootstrap/empirical CI.

    Parameters
    ----------
    values : List[float]
        Array of scalar values across evaluation seeds.

    Returns
    -------
    Dict[str, float] with keys: mean, std, median, q25, q75, ci_lower_95, ci_upper_95.
    """
    clean_vals = [v for v in values if v is not None and not np.isnan(v)]
    if not clean_vals:
        return {
            "mean": float("nan"),
            "std": float("nan"),
            "median": float("nan"),
            "q25": float("nan"),
            "q75": float("nan"),
            "ci_lower_95": float("nan"),
            "ci_upper_95": float("nan"),
            "n_valid": 0,
        }

    arr = np.array(clean_vals, dtype=float)
    n = len(arr)
    mean_val = float(np.mean(arr))
    std_val = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    med_val = float(np.median(arr))
    q25 = float(np.percentile(arr, 25))
    q75 = float(np.percentile(arr, 75))

    # Student-t or Normal 95% interval for the mean
    if n > 1:
        se = std_val / np.sqrt(n)
        ci_low = mean_val - 1.96 * se
        ci_high = mean_val + 1.96 * se
    else:
        ci_low = mean_val
        ci_high = mean_val

    return {
        "mean": mean_val,
        "std": std_val,
        "median": med_val,
        "q25": q25,
        "q75": q75,
        "ci_lower_95": ci_low,
        "ci_upper_95": ci_high,
        "n_valid": n,
    }

