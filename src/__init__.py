# AMR Sentinel source package
from src.generator import GeneratorConfig, SyntheticAMRGenerator
from src.validator import DataValidator, ValidationResult
from src.detector_threshold import FixedThresholdDetector, ThresholdDetectorConfig
from src.detector_cusum import CUSUMDetector, CUSUMDetectorConfig
from src.evaluator import (
    DetectorEvaluator,
    StableEvalResult,
    ShiftEvalResult,
    MultiSeedSummary,
)
from src.baseline_estimator import (
    BaselineResult,
    BaselineStatus,
    WilsonScoreInterval,
)
from src.baseline_integrity import (
    BaselineIntegrityEngine,
    BaselineIntegrityConfig,
    TrendAssessor,
    ChangePointAssessor,
)
from src.integrated_pipeline import (
    IntegratedSurveillancePipeline,
    PipelineRunResult,
    STRATEGY_FIXED_THRESHOLD,
    STRATEGY_UNSCREENED_CUSUM,
    STRATEGY_INTEGRITY_GATED_CUSUM,
    STRATEGY_REVIEW_OVERRIDE_CUSUM,
    ALL_STRATEGIES,
)
from src.integrated_evaluator import (
    IntegratedEvaluator,
    BaselineEvaluationMetrics,
    StrategyEvaluationMetrics,
    calculate_uncertainty_summary,
)

__all__ = [
    "GeneratorConfig",
    "SyntheticAMRGenerator",
    "DataValidator",
    "ValidationResult",
    "FixedThresholdDetector",
    "ThresholdDetectorConfig",
    "CUSUMDetector",
    "CUSUMDetectorConfig",
    "DetectorEvaluator",
    "StableEvalResult",
    "ShiftEvalResult",
    "MultiSeedSummary",
    "BaselineResult",
    "BaselineStatus",
    "WilsonScoreInterval",
    "BaselineIntegrityEngine",
    "BaselineIntegrityConfig",
    "TrendAssessor",
    "ChangePointAssessor",
    "IntegratedSurveillancePipeline",
    "PipelineRunResult",
    "STRATEGY_FIXED_THRESHOLD",
    "STRATEGY_UNSCREENED_CUSUM",
    "STRATEGY_INTEGRITY_GATED_CUSUM",
    "STRATEGY_REVIEW_OVERRIDE_CUSUM",
    "ALL_STRATEGIES",
    "IntegratedEvaluator",
    "BaselineEvaluationMetrics",
    "StrategyEvaluationMetrics",
    "calculate_uncertainty_summary",
]
