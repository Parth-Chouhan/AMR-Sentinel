"""
src/integrated_pipeline.py
==========================
End-to-End Integrated AMR Surveillance Pipeline for AMR Sentinel (Milestone 6).

ALL DATA PRODUCED OR PROCESSED BY THIS MODULE IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied. This module is for research evaluation only.

Purpose
-------
Orchestrates the sequential evaluation of multiple AMR surveillance strategies
on identical synthetic datasets while strictly enforcing:
1. Complete ground-truth separation (detectors and baseline integrity engines
   never receive or access ground truth).
2. Four paired surveillance strategies:
   - Strategy A: Fixed-Threshold Detector (global threshold = 0.30)
   - Strategy B: Unscreened CUSUM (delta = 0.10, h = 8.0, internal legacy calibration)
   - Strategy C: Integrity-Gated CUSUM (only ACCEPTED baselines enter monitoring)
   - Strategy D: Integrity-Gated CUSUM with Explicit Review Override
                 (research-only arm, documented override, REJECTED remains ineligible)
3. Full tracking of operational runtimes, baseline integrity status, and observation
   dispositions.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd

from src.baseline_estimator import BaselineResult, BaselineStatus
from src.baseline_integrity import BaselineIntegrityConfig, BaselineIntegrityEngine
from src.detector_cusum import (
    CUSUMDetector,
    CUSUMDetectorConfig,
    DISP_INVALID,
    DISP_SCORED,
    DISP_SKIPPED,
)
from src.detector_threshold import FixedThresholdDetector, ThresholdDetectorConfig

# ---------------------------------------------------------------------------
# Constants & Strategy Names
# ---------------------------------------------------------------------------

STRATEGY_FIXED_THRESHOLD = "fixed_threshold"
STRATEGY_UNSCREENED_CUSUM = "unscreened_cusum"
STRATEGY_INTEGRITY_GATED_CUSUM = "integrity_gated_cusum"
STRATEGY_REVIEW_OVERRIDE_CUSUM = "review_override_cusum"

ALL_STRATEGIES = (
    STRATEGY_FIXED_THRESHOLD,
    STRATEGY_UNSCREENED_CUSUM,
    STRATEGY_INTEGRITY_GATED_CUSUM,
    STRATEGY_REVIEW_OVERRIDE_CUSUM,
)

REQUIRED_INPUT_COLUMNS: Set[str] = {"lab_id", "month", "n_tested", "n_resistant"}

FORBIDDEN_GROUND_TRUTH_COLUMNS: Set[str] = {
    "p_baseline",
    "delta",
    "change_point",
    "change_point_month",
    "ground_truth",
    "true_resistance_probability",
    "actual_shift_magnitude",
    "scenario",
    "shift_type",
}


# ---------------------------------------------------------------------------
# Result Data Structures
# ---------------------------------------------------------------------------


@dataclass
class PipelineRunResult:
    """
    Structured outcome of running the integrated pipeline on a single observation dataset.

    Attributes
    ----------
    strategy_outputs : Dict[str, pd.DataFrame]
        Scored outputs for each of the 4 surveillance strategies.
    baseline_results : Dict[str, BaselineResult]
        Baseline integrity and estimation results per laboratory from BaselineIntegrityEngine.
    operational_metrics : Dict[str, Any]
        Execution time per component, observation counts, and alert counts.
    dataset_metadata : Dict[str, Any]
        Metadata about the dataset (number of labs, months, rows) without ground truth.
    """

    strategy_outputs: Dict[str, pd.DataFrame]
    baseline_results: Dict[str, BaselineResult]
    operational_metrics: Dict[str, Any]
    dataset_metadata: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Integrated Pipeline Orchestrator
# ---------------------------------------------------------------------------


class IntegratedSurveillancePipeline:
    """
    End-to-end evaluation pipeline orchestrator for AMR Sentinel.

    Executes all four surveillance strategies on identical input data and collects
    comparative outputs under strict scientific controls.
    """

    def __init__(
        self,
        threshold_config: Optional[ThresholdDetectorConfig] = None,
        cusum_config: Optional[CUSUMDetectorConfig] = None,
        integrity_config: Optional[BaselineIntegrityConfig] = None,
    ) -> None:
        # Strategy A config (default threshold = 0.30)
        if threshold_config is None:
            threshold_config = ThresholdDetectorConfig(threshold=0.30)
        threshold_config.validate()
        self.threshold_config = threshold_config

        # CUSUM base config (default delta = 0.10, h = 8.0, calib_months = 12)
        if cusum_config is None:
            cusum_config = CUSUMDetectorConfig(
                calibration_months=12,
                delta=0.10,
                h=8.0,
                min_calibration_months=6,
            )
        cusum_config.validate()
        self.cusum_config = cusum_config

        # Baseline integrity engine config
        if integrity_config is None:
            integrity_config = BaselineIntegrityConfig(
                calibration_months=12,
                min_valid_observations=6,
                min_coverage_pct=75.0,
                min_total_tested=100,
                trend_alpha=0.05,
                changepoint_alpha=0.05,
            )
        integrity_config.validate()
        self.integrity_config = integrity_config

        # Instantiate persistent detector instances
        self.threshold_detector = FixedThresholdDetector(self.threshold_config)
        self.integrity_engine = BaselineIntegrityEngine(self.integrity_config)

        # CUSUM detectors for different operational modes
        self.unscreened_cusum_detector = CUSUMDetector(
            CUSUMDetectorConfig(
                calibration_months=self.cusum_config.calibration_months,
                delta=self.cusum_config.delta,
                h=self.cusum_config.h,
                min_calibration_months=self.cusum_config.min_calibration_months,
                p_min=self.cusum_config.p_min,
                p_max=self.cusum_config.p_max,
                reset_after_signal=self.cusum_config.reset_after_signal,
                strict_baseline_mode=False,
                allow_review_override=False,
            )
        )

        self.integrity_gated_cusum_detector = CUSUMDetector(
            CUSUMDetectorConfig(
                calibration_months=self.cusum_config.calibration_months,
                delta=self.cusum_config.delta,
                h=self.cusum_config.h,
                min_calibration_months=self.cusum_config.min_calibration_months,
                p_min=self.cusum_config.p_min,
                p_max=self.cusum_config.p_max,
                reset_after_signal=self.cusum_config.reset_after_signal,
                strict_baseline_mode=False,
                allow_review_override=False,
            )
        )

        self.review_override_cusum_detector = CUSUMDetector(
            CUSUMDetectorConfig(
                calibration_months=self.cusum_config.calibration_months,
                delta=self.cusum_config.delta,
                h=self.cusum_config.h,
                min_calibration_months=self.cusum_config.min_calibration_months,
                p_min=self.cusum_config.p_min,
                p_max=self.cusum_config.p_max,
                reset_after_signal=self.cusum_config.reset_after_signal,
                strict_baseline_mode=False,
                allow_review_override=True,  # Documented research override
            )
        )

    # ------------------------------------------------------------------
    # Public Execution API
    # ------------------------------------------------------------------

    def run(self, obs_df: pd.DataFrame) -> PipelineRunResult:
        """
        Execute the full pipeline across all four surveillance strategies.

        Parameters
        ----------
        obs_df : pd.DataFrame
            Surveillance dataset containing observed counts. Must NOT contain
            any ground truth columns (change_point, delta, p_baseline, etc.).

        Returns
        -------
        PipelineRunResult
            Structured result containing strategy outputs, baselines, and operational timings.
        """
        self._validate_input_dataframe(obs_df)

        # Prepare pure observed data
        clean_obs = obs_df[["lab_id", "month", "n_tested", "n_resistant"]].copy()

        n_labs = clean_obs["lab_id"].nunique()
        n_months = clean_obs["month"].nunique()
        n_total_rows = len(clean_obs)

        operational_metrics: Dict[str, Any] = {
            "n_labs": n_labs,
            "n_months": n_months,
            "n_total_rows": n_total_rows,
            "timing_seconds": {},
            "alert_counts": {},
            "scored_row_counts": {},
        }

        # --------------------------------------------------------------
        # Step 1: Strategy A — Fixed Threshold Detection
        # --------------------------------------------------------------
        t0 = time.perf_counter()
        fixed_res = self.threshold_detector.detect(clean_obs)
        t_fixed = time.perf_counter() - t0
        operational_metrics["timing_seconds"][STRATEGY_FIXED_THRESHOLD] = t_fixed
        operational_metrics["alert_counts"][STRATEGY_FIXED_THRESHOLD] = int(
            fixed_res["alert"].sum()
        )
        operational_metrics["scored_row_counts"][STRATEGY_FIXED_THRESHOLD] = int(
            (fixed_res["disposition"] == DISP_SCORED).sum()
        )

        # --------------------------------------------------------------
        # Step 2: Baseline Integrity Assessment & Baseline Estimation
        # --------------------------------------------------------------
        t0 = time.perf_counter()
        baseline_results = self.integrity_engine.evaluate_all(clean_obs)
        t_integrity = time.perf_counter() - t0
        operational_metrics["timing_seconds"]["baseline_integrity_engine"] = t_integrity

        # --------------------------------------------------------------
        # Step 3: Strategy B — Unscreened CUSUM (Internal Calibration)
        # --------------------------------------------------------------
        t0 = time.perf_counter()
        unscreened_res = self.unscreened_cusum_detector.detect(clean_obs)
        t_unscreened = time.perf_counter() - t0
        operational_metrics["timing_seconds"][STRATEGY_UNSCREENED_CUSUM] = t_unscreened
        operational_metrics["alert_counts"][STRATEGY_UNSCREENED_CUSUM] = int(
            unscreened_res["alert"].sum()
        )
        operational_metrics["scored_row_counts"][STRATEGY_UNSCREENED_CUSUM] = int(
            (unscreened_res["disposition"] == DISP_SCORED).sum()
        )

        # --------------------------------------------------------------
        # Step 4: Strategy C — Integrity-Gated CUSUM
        # --------------------------------------------------------------
        t0 = time.perf_counter()
        gated_res = self.integrity_gated_cusum_detector.detect(
            clean_obs, external_baselines=baseline_results
        )
        t_gated = time.perf_counter() - t0
        operational_metrics["timing_seconds"][STRATEGY_INTEGRITY_GATED_CUSUM] = t_gated
        operational_metrics["alert_counts"][STRATEGY_INTEGRITY_GATED_CUSUM] = int(
            gated_res["alert"].sum()
        )
        operational_metrics["scored_row_counts"][STRATEGY_INTEGRITY_GATED_CUSUM] = int(
            (gated_res["disposition"] == DISP_SCORED).sum()
        )

        # --------------------------------------------------------------
        # Step 5: Strategy D — Integrity-Gated CUSUM with Review Override
        # --------------------------------------------------------------
        t0 = time.perf_counter()
        override_res = self.review_override_cusum_detector.detect(
            clean_obs, external_baselines=baseline_results
        )
        t_override = time.perf_counter() - t0
        operational_metrics["timing_seconds"][STRATEGY_REVIEW_OVERRIDE_CUSUM] = t_override
        operational_metrics["alert_counts"][STRATEGY_REVIEW_OVERRIDE_CUSUM] = int(
            override_res["alert"].sum()
        )
        operational_metrics["scored_row_counts"][STRATEGY_REVIEW_OVERRIDE_CUSUM] = int(
            (override_res["disposition"] == DISP_SCORED).sum()
        )

        # Total pipeline runtime
        operational_metrics["timing_seconds"]["total_pipeline"] = (
            t_fixed + t_integrity + t_unscreened + t_gated + t_override
        )

        # Annotate Strategy outputs with strategy label and research flags
        fixed_res["strategy"] = STRATEGY_FIXED_THRESHOLD
        unscreened_res["strategy"] = STRATEGY_UNSCREENED_CUSUM
        gated_res["strategy"] = STRATEGY_INTEGRITY_GATED_CUSUM
        override_res["strategy"] = STRATEGY_REVIEW_OVERRIDE_CUSUM
        override_res["is_research_override"] = True

        strategy_outputs = {
            STRATEGY_FIXED_THRESHOLD: fixed_res,
            STRATEGY_UNSCREENED_CUSUM: unscreened_res,
            STRATEGY_INTEGRITY_GATED_CUSUM: gated_res,
            STRATEGY_REVIEW_OVERRIDE_CUSUM: override_res,
        }

        dataset_meta = {
            "n_labs": n_labs,
            "n_months": n_months,
            "n_total_rows": n_total_rows,
            "labs": sorted(clean_obs["lab_id"].unique()),
        }

        return PipelineRunResult(
            strategy_outputs=strategy_outputs,
            baseline_results=baseline_results,
            operational_metrics=operational_metrics,
            dataset_metadata=dataset_meta,
        )

    # ------------------------------------------------------------------
    # Safeguard Checks
    # ------------------------------------------------------------------

    def _validate_input_dataframe(self, df: pd.DataFrame) -> None:
        """Verify presence of required columns and absence of simulation ground truth."""
        missing = REQUIRED_INPUT_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(
                f"IntegratedSurveillancePipeline: input DataFrame missing required columns: {sorted(missing)}"
            )

        forbidden = FORBIDDEN_GROUND_TRUTH_COLUMNS.intersection(set(df.columns))
        if forbidden:
            raise ValueError(
                f"IntegratedSurveillancePipeline: input DataFrame contains forbidden ground truth columns: {sorted(forbidden)}"
            )

