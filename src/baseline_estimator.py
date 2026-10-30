"""
src/baseline_estimator.py
=========================
Statistical baseline estimation and uncertainty quantification for AMR surveillance.

ALL DATA PRODUCED OR PROCESSED BY THIS MODULE IS ENTIRELY SYNTHETIC.
No real patient records, clinical isolates, or identifiable health data
are used or implied. This module is for research purposes only.

Purpose
-------
Provides structured estimation of laboratory-specific baseline resistance
probabilities (p0) along with 95% Wilson score confidence intervals,
completeness metrics, and calibration metadata.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Status Enumeration
# ---------------------------------------------------------------------------


class BaselineStatus(str, Enum):
    """
    Integrity status of an estimated historical baseline.

    ACCEPTED : Historical data meets quality criteria with no detected
               contamination. Approved for CUSUM monitoring.
    REVIEW   : Potential instability, suspicious trend, abrupt shift,
               borderline coverage, or low sample volume. Requires
               explicit human review or research override.
    REJECTED : Insufficient historical data, severe missingness, invalid
               records, or hard structural failures. Prohibited from
               initializing CUSUM monitoring.
    """

    ACCEPTED = "ACCEPTED"
    REVIEW = "REVIEW"
    REJECTED = "REJECTED"


# ---------------------------------------------------------------------------
# Confidence Interval Result
# ---------------------------------------------------------------------------


@dataclass
class WilsonScoreInterval:
    """
    Wilson score confidence interval for a pooled binomial proportion.

    Parameters
    ----------
    proportion : float
        Sample proportion (r / n).
    ci_lower : float
        Lower bound of the score confidence interval, clamped to [0, 1].
    ci_upper : float
        Upper bound of the score confidence interval, clamped to [0, 1].
    confidence_level : float
        Nominal coverage probability (default 0.95).
    total_tested : int
        Denominator (n).
    total_resistant : int
        Numerator (r).

    Methodological & Statistical Notes
    -----------------------------------
    The Wilson interval is an inverted score test confidence interval (not an
    exact confidence interval such as Clopper-Pearson). While it exhibits
    excellent average coverage close to the nominal level (0.95) and behaves
    well near boundary values (p=0 and p=1), it relies strictly on the assumption
    of independent Bernoulli trials.
    
    WARNING ON CLUSTERING & OVERDISPERSION:
    In longitudinal AMR surveillance data, observations from the same laboratory
    may be clustered, subject to unobserved monthly random effects, or overdispersed
    relative to a pure binomial process. In such conditions, standard errors are
    underestimated and the Wilson score confidence interval will understate true
    sampling uncertainty.
    """

    proportion: float
    ci_lower: float
    ci_upper: float
    confidence_level: float
    total_tested: int
    total_resistant: int

    @classmethod
    def calculate(
        cls,
        total_resistant: int,
        total_tested: int,
        confidence_level: float = 0.95,
    ) -> WilsonScoreInterval:
        """
        Calculate Wilson score confidence interval.

        Formula
        -------
        p_hat = r / n
        z = norm.ppf(1 - (1 - conf)/2)
        center = (p_hat + z^2 / (2n)) / (1 + z^2 / n)
        half_width = (z / (1 + z^2 / n)) * sqrt(p_hat(1 - p_hat)/n + z^2 / (4n^2))
        """
        if total_tested <= 0:
            return cls(
                proportion=float("nan"),
                ci_lower=float("nan"),
                ci_upper=float("nan"),
                confidence_level=confidence_level,
                total_tested=total_tested,
                total_resistant=total_resistant,
            )

        r = float(total_resistant)
        n = float(total_tested)
        p_hat = r / n

        # Standard normal quantile for two-sided confidence
        # For 0.95: z ≈ 1.959963984540054
        if math.isclose(confidence_level, 0.95, rel_tol=1e-3):
            z = 1.959963984540054
        else:
            from scipy import stats
            z = stats.norm.ppf(1.0 - (1.0 - confidence_level) / 2.0)

        z2 = z * z
        denom = 1.0 + z2 / n
        center = (p_hat + z2 / (2.0 * n)) / denom
        radicand = (p_hat * (1.0 - p_hat) / n) + (z2 / (4.0 * n * n))
        half_width = (z / denom) * math.sqrt(max(0.0, radicand))

        lower = max(0.0, center - half_width)
        upper = min(1.0, center + half_width)

        if total_resistant == 0:
            lower = 0.0
        if total_resistant == total_tested:
            upper = 1.0

        return cls(
            proportion=p_hat,
            ci_lower=lower,
            ci_upper=upper,
            confidence_level=confidence_level,
            total_tested=total_tested,
            total_resistant=total_resistant,
        )


# ---------------------------------------------------------------------------
# Structured Baseline Result
# ---------------------------------------------------------------------------


@dataclass
class BaselineResult:
    """
    Structured baseline estimation and integrity assessment for a laboratory.

    Attributes
    ----------
    laboratory_id : str
        Unique laboratory identifier.
    baseline_probability : Optional[float]
        Estimated pooled baseline p0, or None if REJECTED.
    confidence_interval : Optional[WilsonScoreInterval]
        95% Wilson confidence interval, or None if REJECTED.
    calibration_start_month : int
        First month index of the calibration period (typically 0).
    calibration_end_month : int
        Exclusive end month index of the calibration period (typically 12).
    expected_observations : int
        Total calendar months expected in calibration window.
    valid_observations : int
        Number of scored/valid monthly observations.
    missing_observations : int
        Number of missing (NaN) observations in window.
    total_tested : int
        Pooled tested isolate count across valid calibration months.
    total_resistant : int
        Pooled resistant isolate count across valid calibration months.
    integrity_status : BaselineStatus
        ACCEPTED, REVIEW, or REJECTED.
    assessment_reasons : List[str]
        Machine-readable reason codes explaining status assignment.
    explanation : str
        Human-readable summary of baseline suitability.
    trend_assessment : Optional[dict]
        Statistical trend test results (slope, p-value, direction).
    change_point_assessment : Optional[dict]
        Historical change-point scan results (max LRT statistic, p-value).
    is_usable_for_monitoring : bool
        True only if integrity_status == ACCEPTED (or approved override).
    """

    laboratory_id: str
    baseline_probability: Optional[float]
    confidence_interval: Optional[WilsonScoreInterval]
    calibration_start_month: int
    calibration_end_month: int
    expected_observations: int
    valid_observations: int
    missing_observations: int
    total_tested: int
    total_resistant: int
    integrity_status: BaselineStatus
    assessment_reasons: List[str] = field(default_factory=list)
    explanation: str = ""
    trend_assessment: Optional[dict] = None
    change_point_assessment: Optional[dict] = None
    is_usable_for_monitoring: bool = False

    def to_dict(self) -> dict:
        """Convert result to flat dictionary for tabular reporting."""
        ci = self.confidence_interval
        return {
            "laboratory_id": self.laboratory_id,
            "baseline_probability": self.baseline_probability,
            "ci_lower": ci.ci_lower if ci else None,
            "ci_upper": ci.ci_upper if ci else None,
            "calibration_start_month": self.calibration_start_month,
            "calibration_end_month": self.calibration_end_month,
            "expected_observations": self.expected_observations,
            "valid_observations": self.valid_observations,
            "missing_observations": self.missing_observations,
            "coverage_pct": round(
                (self.valid_observations / self.expected_observations * 100.0)
                if self.expected_observations > 0
                else 0.0,
                2,
            ),
            "total_tested": self.total_tested,
            "total_resistant": self.total_resistant,
            "integrity_status": self.integrity_status.value,
            "is_usable_for_monitoring": self.is_usable_for_monitoring,
            "reason_codes": "; ".join(self.assessment_reasons),
            "explanation": self.explanation,
        }
