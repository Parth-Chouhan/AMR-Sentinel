"""
src/baseline_integrity.py
=========================
Baseline Integrity Engine for AMR Sentinel.

Evaluates whether historical surveillance data within a designated calibration
window (default months 0-11) is statistically and structurally suitable for
establishing reference resistance baselines (p0).

Responsibilities
----------------
1. Data Completeness & Coverage Validation:
   - Tracks expected months, missing records, invalid counts.
   - Enforces configurable completeness thresholds.
2. Sample Size & Volume Sufficiency:
   - Evaluates pooled isolate volume and monthly sample dispersion.
3. Historical Trend Assessment:
   - Maximum-likelihood weighted binomial logistic regression across calibration months.
   - Categorizes series as: increasing, decreasing, no_trend, or inconclusive.
4. Abrupt Historical Change-Point Screening:
   - Profile likelihood-ratio test across historical split candidates.
5. Baseline Status Decision:
   - Assigns ACCEPTED, REVIEW, or REJECTED with explicit machine-readable codes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
from scipy import optimize, stats

from src.baseline_estimator import (
    BaselineResult,
    BaselineStatus,
    WilsonScoreInterval,
)

# ---------------------------------------------------------------------------
# Constants & Reason Codes
# ---------------------------------------------------------------------------

REASON_ACCEPTED_CLEAN = "ACCEPT_CLEAN_STABLE"
REASON_ACCEPTED_LOW_VARIANCE = "ACCEPT_LOW_NOISE"

REASON_REJECT_INSUFFICIENT_OBS = "REJECT_INSUFFICIENT_OBSERVATIONS"
REASON_REJECT_LOW_COVERAGE = "REJECT_COVERAGE_BELOW_THRESHOLD"
REASON_REJECT_INVALID_DATA = "REJECT_STRUCTURALLY_INVALID_DATA"
REASON_REJECT_DUPLICATE_RECORDS = "REJECT_DUPLICATE_MONTH_RECORDS"
REASON_REJECT_ZERO_TESTED = "REJECT_ZERO_TOTAL_TESTED"

REASON_REVIEW_SIGNIFICANT_INCREASING_TREND = "REVIEW_SIGNIFICANT_INCREASING_TREND"
REASON_REVIEW_SIGNIFICANT_DECREASING_TREND = "REVIEW_SIGNIFICANT_DECREASING_TREND"
REASON_REVIEW_DETECTED_CHANGE_POINT = "REVIEW_DETECTED_HISTORICAL_CHANGE_POINT"
REASON_REVIEW_LOW_SAMPLE_VOLUME = "REVIEW_LOW_SAMPLE_VOLUME"
REASON_REVIEW_HIGH_UNCERTAINTY = "REVIEW_WIDE_CONFIDENCE_INTERVAL"
REASON_REVIEW_BORDERLINE_COVERAGE = "REVIEW_BORDERLINE_COVERAGE"

REQUIRED_COLUMNS: Set[str] = {"lab_id", "month", "n_tested", "n_resistant"}
FORBIDDEN_GROUND_TRUTH: Set[str] = {
    "p_baseline",
    "delta",
    "change_point",
    "change_point_month",
    "ground_truth",
    "true_resistance_probability",
    "actual_shift_magnitude",
    "scenario",
}


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


@dataclass
class BaselineIntegrityConfig:
    """
    Configuration parameters for the Baseline Integrity Engine.

    Parameters
    ----------
    calibration_months : int (default 12)
        Expected historical calibration window [0, calibration_months - 1].
    min_valid_observations : int (default 6)
        Hard minimum number of scored monthly observations required.
    min_coverage_pct : float (default 75.0)
        Minimum percentage of calendar months present (e.g. 75% = 9 of 12).
    min_total_tested : int (default 100)
        Minimum pooled tested isolates across calibration window for acceptance.
    trend_alpha : float (default 0.05)
        Significance level for weighted logistic regression trend test.
    changepoint_alpha : float (default 0.05)
        Significance level for historical likelihood-ratio change-point test.
    max_ci_width : float (default 0.25)
        Maximum allowable width of 95% Wilson confidence interval for acceptance.
    p_min : float (default 0.005)
        Lower clamp bound for estimated baseline probability.
    p_max : float (default 0.995)
        Upper clamp bound for estimated baseline probability.
    """

    calibration_months: int = 12
    min_valid_observations: int = 6
    min_coverage_pct: float = 75.0
    min_total_tested: int = 100
    trend_alpha: float = 0.05
    changepoint_alpha: float = 0.05
    max_ci_width: float = 0.25
    p_min: float = 0.005
    p_max: float = 0.995

    def validate(self) -> None:
        if self.calibration_months < 2:
            raise ValueError(f"calibration_months must be >= 2, got {self.calibration_months}")
        if self.min_valid_observations < 1:
            raise ValueError(f"min_valid_observations must be >= 1, got {self.min_valid_observations}")
        if self.min_valid_observations > self.calibration_months:
            raise ValueError(
                f"min_valid_observations ({self.min_valid_observations}) cannot exceed "
                f"calibration_months ({self.calibration_months})"
            )
        if not (0.0 < self.min_coverage_pct <= 100.0):
            raise ValueError(f"min_coverage_pct must be in (0, 100], got {self.min_coverage_pct}")
        if self.min_total_tested < 1:
            raise ValueError(f"min_total_tested must be >= 1, got {self.min_total_tested}")
        if not (0.0 < self.trend_alpha < 0.5):
            raise ValueError(f"trend_alpha must be in (0, 0.5), got {self.trend_alpha}")
        if not (0.0 < self.changepoint_alpha < 0.5):
            raise ValueError(f"changepoint_alpha must be in (0, 0.5), got {self.changepoint_alpha}")


# ---------------------------------------------------------------------------
# Assessment Components
# ---------------------------------------------------------------------------


class TrendAssessor:
    """
    Weighted binomial logistic regression for short historical monthly series.

    Model:
        logit(p_t) = beta_0 + beta_1 * month_t
    Weighting:
        n_tested_t isolates per monthly trial.
    """

    @staticmethod
    def assess(
        months: np.ndarray,
        r_counts: np.ndarray,
        n_counts: np.ndarray,
        alpha: float = 0.05,
    ) -> dict:
        """
        Fit weighted binomial logistic regression using maximum likelihood.

        Returns
        -------
        dict with keys:
            direction: 'increasing', 'decreasing', 'no_trend', or 'inconclusive'
            slope_beta1: float
            odds_ratio_per_month: float
            se_beta1: float
            z_statistic: float
            p_value: float
            is_significant: bool
        """
        if len(months) < 3 or np.sum(n_counts) == 0:
            return {
                "direction": "inconclusive",
                "slope_beta1": 0.0,
                "odds_ratio_per_month": 1.0,
                "se_beta1": float("nan"),
                "z_statistic": 0.0,
                "p_value": 1.0,
                "is_significant": False,
                "explanation": "Insufficient distinct months (< 3) for trend estimation",
            }

        total_r = int(np.sum(r_counts))
        total_n = int(np.sum(n_counts))

        # Check for boundary degeneration (0% or 100% resistance across all months)
        if total_r == 0 or total_r == total_n:
            return {
                "direction": "no_trend",
                "slope_beta1": 0.0,
                "odds_ratio_per_month": 1.0,
                "se_beta1": 0.0,
                "z_statistic": 0.0,
                "p_value": 1.0,
                "is_significant": False,
                "explanation": "Invariant response (constant zero or 100% resistance)",
            }

        # Fisher-scoring / Newton-Raphson optimization
        p_pool = max(0.01, min(0.99, total_r / total_n))
        b0_init = math.log(p_pool / (1.0 - p_pool))
        init_params = np.array([b0_init, 0.0])

        def neg_log_lik(params):
            b0, b1 = params
            eta = np.clip(b0 + b1 * months, -30.0, 30.0)
            p = 1.0 / (1.0 + np.exp(-eta))
            p = np.clip(p, 1e-6, 1.0 - 1e-6)
            ll = np.sum(r_counts * np.log(p) + (n_counts - r_counts) * np.log(1.0 - p))
            return -ll

        def grad(params):
            b0, b1 = params
            eta = np.clip(b0 + b1 * months, -30.0, 30.0)
            p = 1.0 / (1.0 + np.exp(-eta))
            g0 = np.sum(r_counts - n_counts * p)
            g1 = np.sum((r_counts - n_counts * p) * months)
            return np.array([-g0, -g1])

        res = optimize.minimize(neg_log_lik, init_params, jac=grad, method="BFGS")

        if not res.success:
            return {
                "direction": "inconclusive",
                "slope_beta1": 0.0,
                "odds_ratio_per_month": 1.0,
                "se_beta1": float("nan"),
                "z_statistic": 0.0,
                "p_value": 1.0,
                "is_significant": False,
                "explanation": "Optimization failed to achieve convergence",
            }

        b1 = float(res.x[1])

        # Direct analytical Observed Fisher Information matrix for stability:
        # X = [1, month], W = diag(n_i * p_i * (1 - p_i)), Information I = X.T @ W @ X
        p_hat = np.clip(1.0 / (1.0 + np.exp(-(res.x[0] + res.x[1] * months))), 1e-6, 1.0 - 1e-6)
        w = n_counts * p_hat * (1.0 - p_hat)
        X = np.column_stack([np.ones_like(months), months])
        info_mat = X.T @ (X * w[:, None])

        try:
            cov_mat = np.linalg.inv(info_mat)
            variance_b1 = float(cov_mat[1, 1])
        except np.linalg.LinAlgError:
            variance_b1 = float(res.hess_inv[1, 1]) if hasattr(res, "hess_inv") else float("nan")

        if np.isnan(variance_b1) or variance_b1 <= 0.0:
            return {
                "direction": "inconclusive",
                "slope_beta1": b1,
                "odds_ratio_per_month": math.exp(np.clip(b1, -10.0, 10.0)),
                "se_beta1": float("nan"),
                "z_statistic": 0.0,
                "p_value": 1.0,
                "is_significant": False,
                "explanation": "Hessian inversion failed or yielded non-positive variance",
            }

        se_b1 = math.sqrt(variance_b1)
        z = b1 / se_b1
        p_val = 2.0 * (1.0 - stats.norm.cdf(abs(z)))
        is_sig = bool(p_val < alpha)

        if is_sig:
            direction = "increasing" if b1 > 0 else "decreasing"
        else:
            direction = "no_trend"

        return {
            "direction": direction,
            "slope_beta1": b1,
            "odds_ratio_per_month": math.exp(np.clip(b1, -10.0, 10.0)),
            "se_beta1": se_b1,
            "z_statistic": z,
            "p_value": float(p_val),
            "is_significant": is_sig,
            "explanation": (
                f"{direction.capitalize()} trend detected (slope={b1:.4f}, OR={math.exp(b1):.4f}, "
                f"p={p_val:.4e}, alpha={alpha})"
            ),
        }


class ChangePointAssessor:
    """
    Profile likelihood-ratio screening for abrupt historical shifts in calibration data.

    Evaluates whether splitting historical months into two homogeneous epochs:
      Epoch 1: t <= tau (baseline p1)
      Epoch 2: t > tau  (baseline p2)
    provides statistically significant improvement over constant baseline p0.
    """

    @staticmethod
    def assess(
        months: np.ndarray,
        r_counts: np.ndarray,
        n_counts: np.ndarray,
        alpha: float = 0.05,
    ) -> dict:
        """
        Scan all feasible split points tau and compute max Likelihood-Ratio Test statistic.

        LRT = 2 * (LL_split - LL_pooled) ~ Chi-Square(df=1) asymptotically.
        """
        k = len(months)
        # Require at least 2 observations on each side of the candidate split
        if k < 5:
            return {
                "has_change_point": False,
                "best_split_month": None,
                "lrt_statistic": 0.0,
                "p_value": 1.0,
                "explanation": "Insufficient historical points (< 5) for change-point scan",
            }

        total_r = np.sum(r_counts)
        total_n = np.sum(n_counts)
        if total_n == 0:
            return {
                "has_change_point": False,
                "best_split_month": None,
                "lrt_statistic": 0.0,
                "p_value": 1.0,
                "explanation": "Zero isolates tested across calibration window",
            }

        p_pool = np.clip(total_r / total_n, 1e-6, 1.0 - 1e-6)
        ll_null = np.sum(
            r_counts * np.log(p_pool) + (n_counts - r_counts) * np.log(1.0 - p_pool)
        )

        best_lrt = 0.0
        best_split = None
        best_p1 = p_pool
        best_p2 = p_pool

        # Candidate split indices (index of the last element in pre-shift epoch)
        for split_idx in range(1, k - 2):
            r1 = np.sum(r_counts[: split_idx + 1])
            n1 = np.sum(n_counts[: split_idx + 1])

            r2 = np.sum(r_counts[split_idx + 1 :])
            n2 = np.sum(n_counts[split_idx + 1 :])

            if n1 == 0 or n2 == 0:
                continue

            p1 = np.clip(r1 / n1, 1e-6, 1.0 - 1e-6)
            p2 = np.clip(r2 / n2, 1e-6, 1.0 - 1e-6)

            ll_alt = (
                r1 * np.log(p1)
                + (n1 - r1) * np.log(1.0 - p1)
                + r2 * np.log(p2)
                + (n2 - r2) * np.log(1.0 - p2)
            )

            lrt = 2.0 * max(0.0, ll_alt - ll_null)
            if lrt > best_lrt:
                best_lrt = lrt
                best_split = int(months[split_idx])
                best_p1 = float(p1)
                best_p2 = float(p2)

        # Statistical Correction for Multiple Testing Across Split Points:
        # A naive Chi2(df=1) distribution on max(LRT) severely inflates type I error
        # because the test statistic is the maximum over M = (k - 3) candidate splits.
        # Under the null hypothesis, Davies (1987) / Bonferroni bounds apply.
        n_candidate_splits = max(1, k - 3)
        p_val_asymptotic = 1.0 - stats.chi2.cdf(best_lrt, df=1)
        p_val_adjusted = min(1.0, p_val_asymptotic * n_candidate_splits)

        # Require both statistically adjusted significance (p_adj < alpha)
        # AND practical clinical magnitude (|p2 - p1| >= 0.04)
        has_cp = bool(p_val_adjusted < alpha and abs(best_p2 - best_p1) >= 0.04)

        return {
            "has_change_point": has_cp,
            "best_split_month": best_split,
            "lrt_statistic": float(best_lrt),
            "p_value": float(p_val_adjusted),
            "p_value_raw": float(p_val_asymptotic),
            "n_candidate_splits": n_candidate_splits,
            "p1_pre": best_p1,
            "p2_post": best_p2,
            "explanation": (
                f"Candidate shift at month {best_split}: p1={best_p1:.3f} -> p2={best_p2:.3f} "
                f"(LRT={best_lrt:.2f}, p_adj={p_val_adjusted:.4e}, splits={n_candidate_splits})"
                if has_cp
                else "No statistically significant abrupt change point detected"
            ),
        }


# ---------------------------------------------------------------------------
# Baseline Integrity Engine
# ---------------------------------------------------------------------------


class BaselineIntegrityEngine:
    """
    Evaluates historical laboratory surveillance data for baseline calibration.

    Inspects observations within months 0 to calibration_months - 1.
    Performs data completeness, sample sufficiency, trend, and change-point tests.
    Assigns ACCEPTED, REVIEW, or REJECTED status with full diagnostic explanation.
    """

    def __init__(self, config: Optional[BaselineIntegrityConfig] = None) -> None:
        if config is None:
            config = BaselineIntegrityConfig()
        config.validate()
        self.config = config

    def evaluate_all(self, obs_df: pd.DataFrame) -> Dict[str, BaselineResult]:
        """
        Evaluate baseline integrity and estimate baselines for all laboratories.

        Parameters
        ----------
        obs_df : pd.DataFrame
            Historical surveillance data containing at minimum:
            lab_id, month, n_tested, n_resistant.
            Must NOT contain simulation ground-truth columns.

        Returns
        -------
        Dict[str, BaselineResult]
            lab_id -> structured BaselineResult object.
        """
        self._check_columns(obs_df)
        results: Dict[str, BaselineResult] = {}

        for lab_id, group in obs_df.groupby("lab_id"):
            results[str(lab_id)] = self.evaluate_laboratory(str(lab_id), group)

        return results

    def evaluate_laboratory(
        self,
        lab_id: str,
        lab_obs: pd.DataFrame,
    ) -> BaselineResult:
        """Evaluate baseline suitability and estimate p0 for a single laboratory."""
        calib_cutoff = self.config.calibration_months
        calib_data = lab_obs[lab_obs["month"] < calib_cutoff].copy()

        expected_obs = calib_cutoff
        reasons: List[str] = []

        # 1. Structural Validation & Duplicates
        months_seen = set()
        has_duplicates = False
        for _, row in calib_data.iterrows():
            m = row["month"]
            if pd.notna(m):
                m_int = int(m)
                if m_int in months_seen:
                    has_duplicates = True
                months_seen.add(m_int)

        if has_duplicates:
            reasons.append(REASON_REJECT_DUPLICATE_RECORDS)
            return self._build_rejected_result(
                lab_id=lab_id,
                expected_obs=expected_obs,
                valid_obs=0,
                missing_obs=0,
                total_n=0,
                total_r=0,
                reasons=reasons,
                explanation="Duplicate laboratory-month observations detected in calibration data",
            )

        # 2. Extract Valid Rows
        valid_months: List[int] = []
        valid_tested: List[int] = []
        valid_resistant: List[int] = []
        n_missing = 0
        has_invalid = False

        for _, row in calib_data.iterrows():
            nt_raw = row["n_tested"]
            nr_raw = row["n_resistant"]
            m_raw = row["month"]

            if pd.isna(nt_raw) or pd.isna(nr_raw):
                n_missing += 1
                continue

            try:
                nt = int(nt_raw)
                nr = int(nr_raw)
                m = int(m_raw)
            except (ValueError, TypeError):
                has_invalid = True
                continue

            if nt <= 0 or nr < 0 or nr > nt:
                has_invalid = True
                continue

            valid_months.append(m)
            valid_tested.append(nt)
            valid_resistant.append(nr)

        valid_obs = len(valid_tested)
        total_tested = sum(valid_tested)
        total_resistant = sum(valid_resistant)
        coverage_pct = (valid_obs / expected_obs) * 100.0 if expected_obs > 0 else 0.0

        if has_invalid:
            reasons.append(REASON_REJECT_INVALID_DATA)

        # 3. Completeness & Coverage Checks
        if valid_obs < self.config.min_valid_observations:
            reasons.append(REASON_REJECT_INSUFFICIENT_OBS)

        if coverage_pct < self.config.min_coverage_pct:
            reasons.append(REASON_REJECT_LOW_COVERAGE)

        if total_tested == 0:
            reasons.append(REASON_REJECT_ZERO_TESTED)

        # If hard rejection criteria are met, terminate assessment
        if any(r.startswith("REJECT_") for r in reasons):
            return self._build_rejected_result(
                lab_id=lab_id,
                expected_obs=expected_obs,
                valid_obs=valid_obs,
                missing_obs=n_missing,
                total_n=total_tested,
                total_r=total_resistant,
                reasons=reasons,
                explanation=f"Hard data-quality failure: {'; '.join(reasons)}",
            )

        # 4. Statistical Baseline & Wilson Interval Estimation
        p0_raw = total_resistant / total_tested
        p0_clamped = max(self.config.p_min, min(p0_raw, self.config.p_max))
        ci = WilsonScoreInterval.calculate(total_resistant, total_tested, confidence_level=0.95)
        ci_width = ci.ci_upper - ci.ci_lower

        # 5. Trend Assessment
        # Sort arrays chronologically
        sort_order = np.argsort(valid_months)
        m_arr = np.array(valid_months, dtype=float)[sort_order]
        r_arr = np.array(valid_resistant, dtype=float)[sort_order]
        n_arr = np.array(valid_tested, dtype=float)[sort_order]

        trend_result = TrendAssessor.assess(
            months=m_arr,
            r_counts=r_arr,
            n_counts=n_arr,
            alpha=self.config.trend_alpha,
        )

        if trend_result["direction"] == "increasing":
            reasons.append(REASON_REVIEW_SIGNIFICANT_INCREASING_TREND)
        elif trend_result["direction"] == "decreasing":
            reasons.append(REASON_REVIEW_SIGNIFICANT_DECREASING_TREND)

        # 6. Change-Point Assessment
        cp_result = ChangePointAssessor.assess(
            months=m_arr,
            r_counts=r_arr,
            n_counts=n_arr,
            alpha=self.config.changepoint_alpha,
        )

        if cp_result["has_change_point"]:
            reasons.append(REASON_REVIEW_DETECTED_CHANGE_POINT)

        # 7. Sample Size & Uncertainty Criteria
        if total_tested < self.config.min_total_tested:
            reasons.append(REASON_REVIEW_LOW_SAMPLE_VOLUME)

        if ci_width > self.config.max_ci_width:
            reasons.append(REASON_REVIEW_HIGH_UNCERTAINTY)

        # 8. Status Decision
        if any(r.startswith("REVIEW_") for r in reasons):
            status = BaselineStatus.REVIEW
            explanation = (
                f"Historical baseline flagged for REVIEW: {'; '.join(reasons)}. "
                f"Requires manual confirmation before CUSUM monitoring."
            )
            usable = False
        else:
            status = BaselineStatus.ACCEPTED
            reasons.append(REASON_ACCEPTED_CLEAN)
            explanation = (
                f"Historical baseline ACCEPTED (p0={p0_clamped:.4f}, 95% CI [{ci.ci_lower:.4f}, {ci.ci_upper:.4f}], "
                f"{valid_obs}/{expected_obs} months, {total_tested} isolates)."
            )
            usable = True

        return BaselineResult(
            laboratory_id=lab_id,
            baseline_probability=p0_clamped,
            confidence_interval=ci,
            calibration_start_month=0,
            calibration_end_month=calib_cutoff,
            expected_observations=expected_obs,
            valid_observations=valid_obs,
            missing_observations=n_missing,
            total_tested=total_tested,
            total_resistant=total_resistant,
            integrity_status=status,
            assessment_reasons=reasons,
            explanation=explanation,
            trend_assessment=trend_result,
            change_point_assessment=cp_result,
            is_usable_for_monitoring=usable,
        )

    def _build_rejected_result(
        self,
        lab_id: str,
        expected_obs: int,
        valid_obs: int,
        missing_obs: int,
        total_n: int,
        total_r: int,
        reasons: List[str],
        explanation: str,
    ) -> BaselineResult:
        """Helper to construct a REJECTED BaselineResult object."""
        return BaselineResult(
            laboratory_id=lab_id,
            baseline_probability=None,
            confidence_interval=None,
            calibration_start_month=0,
            calibration_end_month=self.config.calibration_months,
            expected_observations=expected_obs,
            valid_observations=valid_obs,
            missing_observations=missing_obs,
            total_tested=total_n,
            total_resistant=total_r,
            integrity_status=BaselineStatus.REJECTED,
            assessment_reasons=reasons,
            explanation=explanation,
            trend_assessment=None,
            change_point_assessment=None,
            is_usable_for_monitoring=False,
        )

    def _check_columns(self, df: pd.DataFrame) -> None:
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"BaselineIntegrityEngine: missing columns {sorted(missing)}")
        found = FORBIDDEN_GROUND_TRUTH.intersection(set(df.columns))
        if found:
            raise ValueError(
                f"BaselineIntegrityEngine: ground truth columns forbidden in integrity input: {sorted(found)}"
            )

