# AMR Sentinel — Milestone 9.1
## Existing Repository Architecture and Codebase Audit

**Document:** `docs/architecture/existing_repository_audit.md`  
**Milestone:** 9.1 — Software Architecture Audit  
**Date:** November 2026  
**Status:** Completed  
**Repository Working Context:** Transition from research/experimental framework to full-stack software application.  
**Verified Git HEAD:** `01e0f81` (269 passing automated unit/integration tests).  

---

## 1. Executive Summary

AMR Sentinel has completed Milestones 1 through 8.6, establishing a comprehensive scientific foundation for laboratory-specific antimicrobial resistance (AMR) surveillance. The repository currently contains:
- **Core statistical algorithms:** Sequential binomial CUSUM detection, automated Phase I baseline integrity screening (Davies-corrected changepoint analysis, logistic trend testing), and empirical baseline estimation with Wilson score intervals.
- **Simulation and benchmarking harnesses:** Multi-scenario synthetic isolate generator, 15 stress-testing scenario builders, and multi-seed post-hoc evaluators.
- **Observational AST analysis tools:** NCBI Pathogen Detection MicroBIGG-E metadata retrieval engine and descriptive external AST pipeline.
- **Regression test suite:** 269 automated tests executing in under 12 seconds with 100% pass rates.

As the project transitions to software product development, this audit inspects every file in the repository, classifies existing components by their role in the target software architecture, establishes boundaries between experimental code and production services, and defines reuse strategies that preserve existing validated statistical algorithms without unnecessary rewrites.

---

## 2. Directory Structure and Component Inventory

```
c:\Users\Administrator\Downloads\AMR Sentinel\
├── .gitignore                          # Git ignore rules
├── requirements.txt                    # Project runtime dependencies
├── README.md                           # Top-level repository overview
├── src/                                # Core library and statistical modules
│   ├── __init__.py                     # Package exports
│   ├── baseline_estimator.py           # Baseline estimation and Wilson CIs
│   ├── baseline_integrity.py           # 3-state baseline screening engine
│   ├── detector_cusum.py               # Binomial CUSUM sequential detector
│   ├── detector_threshold.py           # Fixed-threshold comparison detector
│   ├── evaluator.py                    # Legacy single-strategy evaluator
│   ├── external_ast_analysis.py        # External AST analysis utilities
│   ├── generator.py                    # Synthetic AMR isolate generator
│   ├── integrated_evaluator.py         # Multi-strategy benchmark evaluator
│   ├── integrated_pipeline.py          # Multi-strategy evaluation pipeline
│   ├── stress_scenarios.py             # 15 synthetic benchmark scenarios
│   └── validator.py                    # Surveillance DataFrame validator
├── tests/                              # Automated test suite (269 tests)
│   ├── test_audit_milestone_5_1.py     # 4 audit regression tests
│   ├── test_baseline_estimator.py      # 9 baseline estimator tests
│   ├── test_baseline_integrity.py      # 16 baseline integrity gate tests
│   ├── test_detector_cusum.py          # 25 CUSUM detector tests
│   ├── test_detector_threshold.py      # 23 threshold detector tests
│   ├── test_evaluator.py               # 64 legacy evaluator tests
│   ├── test_external_ast_analysis.py   # 16 external AST analysis tests
│   ├── test_generator.py               # 28 synthetic generator tests
│   ├── test_integrated_evaluator.py    # 8 integrated evaluator tests
│   ├── test_integrated_pipeline.py     # 8 integrated pipeline tests
│   ├── test_ncbi_metadata_recovery.py  # 52 NCBI metadata recovery tests
│   └── test_stress_scenarios.py        # 16 stress scenario tests
├── experiments/                        # Research and benchmark execution scripts
│   ├── generate_dataset.py             # Milestone 1 synthetic dataset script
│   ├── run_threshold_detector.py       # Milestone 2 threshold evaluation script
│   ├── run_cusum_comparison.py         # Milestone 3 CUSUM calibration script
│   ├── run_stress_testing.py           # Milestone 4 stress testing script
│   ├── run_baseline_validation.py      # Milestone 5 baseline validation script
│   ├── run_contamination_sensitivity.py # Milestone 5.1 contamination audit script
│   ├── run_integrated_evaluation.py    # Milestone 6 integrated benchmark runner
│   ├── run_evaluation.py               # Milestone 6 evaluation helper
│   ├── run_ncbi_metadata_recovery.py   # Milestone 7.2 metadata recovery script
│   └── run_milestone_7_3_analysis.py   # Milestone 7.3 descriptive analysis runner
└── experiments/results/                # Frozen experimental results & audits
    ├── milestone_1/ ... milestone_8_6/ # Historical milestone outputs & reports
```

---

## 3. Detailed Component Analysis

### 3.1 Core Detection and Statistical Modules (`src/`)

#### 1. `src/detector_cusum.py` (22,754 bytes)
- **Role:** Implementation of the laboratory-specific sequential binomial CUSUM detector.
- **Core Classes:** `CUSUMDetector`, `CUSUMDetectorConfig`.
- **Key Mechanics:**
  - Evaluates in-control baseline hypothesis $H_0: p_t = \hat{p}_0$ against out-of-control alternative $H_1: p_t = \hat{p}_0 + \delta$.
  - Computes sequential log-likelihood ratio (LLR) increments conditioned directly on monthly isolate counts ($n_t$) and resistant counts ($r_t$).
  - Implements neutral increment ($Z_t = 0$) during unobserved/missing months ($n_t = 0$), preserving accumulator state.
  - Clamps probabilities to $[p_{\min}, p_{\max}] = [0.005, 0.995]$ to prevent $\ln(0)$ singularities.
  - Accumulates tabular CUSUM statistic $S_t = \max(0, S_{t-1} + Z_t)$ and triggers alerts when $S_t \ge h$.
  - Supports external baseline injection via `external_baselines` dictionary.
- **Application Reuse Status:** **CORE APPLICATION ENGINE — REUSE UNTOUCHED.**
  This module represents validated, tested algorithmic logic. It should be imported directly by the backend application service layer without modifying its internal calculation methods.

#### 2. `src/baseline_integrity.py` (24,511 bytes)
- **Role:** Implementation of the Phase I historical baseline qualification engine.
- **Core Classes:** `BaselineIntegrityEngine`, `BaselineIntegrityConfig`, `ChangePointAssessor`, `TrendAssessor`.
- **Key Mechanics:**
  - Evaluates historical calibration data ($T_{\text{cal}} = 12$ months).
  - Enforces volume and continuity thresholds ($N_{\text{cal}} \ge 100, T_{\text{valid}} \ge 6$).
  - Executes Davies-corrected generalized likelihood ratio (GLR) changepoint screening to detect unrecognized historical step-shifts.
  - Executes logistic regression Wald test to detect monotonic secular resistance trends.
  - Assigns discrete 3-state disposition: `ACCEPTED`, `REVIEW`, `REJECTED`.
- **Application Reuse Status:** **CORE APPLICATION ENGINE — REUSE UNTOUCHED.**
  Directly reusable as the baseline assessment service.

#### 3. `src/baseline_estimator.py` (9,045 bytes)
- **Role:** Data structures and statistical helpers for baseline resistance probabilities.
- **Core Classes:** `BaselineStatus` (Enum: `ACCEPTED`, `REVIEW`, `REJECTED`), `BaselineResult` (Dataclass), `WilsonScoreInterval` (Dataclass).
- **Key Mechanics:**
  - Computes pooled empirical resistance proportion $\hat{p}_0 = \sum r / \sum n$.
  - Computes 95% Wilson score confidence intervals for binomial proportions.
  - Encapsulates baseline metadata, sample sizes, and status flags.
- **Application Reuse Status:** **CORE DOMAIN MODELS — REUSE DIRECTLY.**
  Can serve as domain value objects and DTOs within the domain layer.

#### 4. `src/detector_threshold.py` (12,325 bytes)
- **Role:** Implementation of the static fixed-threshold comparator detector.
- **Core Classes:** `FixedThresholdDetector`, `ThresholdDetectorConfig`.
- **Key Mechanics:** Triggers alerts when empirical resistance proportion $r_t / n_t \ge T$ (default $T = 0.30$).
- **Application Reuse Status:** **COMPARATIVE SERVICE — REUSE FOR BENCHMARKING/COMPARISON.**
  Useful as a baseline comparator within surveillance dashboards (e.g., displaying fixed threshold alerts alongside CUSUM alerts for clinical context).

---

### 3.2 Data Processing and Pipeline Modules

#### 5. `src/validator.py` (6,868 bytes)
- **Role:** Validates surveillance DataFrames before processing.
- **Core Classes:** `DataValidator`, `ValidationResult`.
- **Key Mechanics:** Checks presence of required columns (`lab_id`, `month`, `n_tested`, `n_resistant`), duplicate `(lab_id, month)` pairs, count ranges ($0 \le n_{\text{resistant}} \le n_{\text{tested}}$), and missing rates.
- **Application Reuse Status:** **ADAPT FOR INGESTION VALIDATION.**
  The business rules inside `DataValidator` should be translated into Pydantic request models and SQLAlchemy database constraints during ingestion.

#### 6. `src/integrated_pipeline.py` (14,484 bytes)
- **Role:** Orchestrates multi-strategy runs across multiple laboratories in an in-memory DataFrame.
- **Core Classes:** `IntegratedSurveillancePipeline`, `PipelineRunResult`.
- **Key Mechanics:** Runs Fixed Threshold, Unscreened CUSUM, Gated CUSUM, and Review-Override CUSUM in sequence, logging operational timings and outputs.
- **Application Reuse Status:** **REFACTOR INTO APPLICATION USE CASES.**
  In an application context, we do not need to run all four research strategies simultaneously on every batch. Instead, the application will provide dedicated services for:
  - `BaselineAssessmentService`: Evaluates historical data and saves `BaselineAssessment` records.
  - `SurveillanceMonitoringService`: Fetches current monthly aggregates and executes Strategy C (or D if override approved), generating `SurveillanceAlert` records.

#### 7. `src/external_ast_analysis.py` (14,885 bytes)
- **Role:** Validates and profiles real-world AST records (NCBI MicroBIGG-E schema).
- **Key Mechanics:** Validates enriched AST schema, computes Wilson score CIs, filters interpretable records (excluding 'not defined'), profiles MIC distributions (mg/L) and disk diffusion zone diameters (mm), and parses geographic metadata.
- **Application Reuse Status:** **REUSE IN AST INGESTION SERVICE.**
  The validation functions and breakpoint interpretation boundaries (strict separation of MIC and disk diffusion; no silent reclassification) directly inform the database schema and ingestion validation layer.

---

### 3.3 Simulation, Scenario, and Benchmark Modules (Research Only)

#### 8. `src/generator.py` (14,308 bytes) & `src/stress_scenarios.py` (20,792 bytes)
- **Role:** Generates synthetic isolate counts via Negative Binomial volume distributions and Beta baseline resistance probabilities; defines the 15 benchmark stress scenarios.
- **Application Role:** **TESTING AND DEMO SEEDING UTILITY.**
  Not part of the production application runtime, but highly valuable for:
  - Database seed scripts (populating demo hospitals, realistic longitudinal monthly data).
  - Integration testing and load testing of API endpoints.
  - Educational demonstrations without exposing real patient AST data.

#### 9. `src/evaluator.py` (24,093 bytes) & `src/integrated_evaluator.py` (21,033 bytes)
- **Role:** Post-hoc evaluation of detector outputs against simulation ground truth (which does not exist in real-world operation).
- **Application Role:** **RESEARCH ARCHIVE / BENCHMARK HARNESS.**
  Preserved in the repository for ongoing regression testing and research verification; not imported by application runtime code.

#### 10. `experiments/*.py` (10 scripts)
- **Role:** Individual execution scripts for Milestones 1 through 7.3.
- **Application Role:** **FROZEN RESEARCH SCRIPTS.**
  Retained untouched in `experiments/` to preserve complete scientific provenance.

---

## 4. Test Suite and Coverage Audit

The repository contains **12 test modules** comprising **269 unit and integration tests** in `tests/`:

| Test Module | Tests | Primary Focus | Application Relevance |
| :--- | :---: | :--- | :--- |
| `test_detector_cusum.py` | 25 | In-control run length, shift sensitivity, accumulator clamp, missing data ($Z=0$), external baseline injection | **High:** Verifies core detection kernel |
| `test_baseline_integrity.py` | 16 | Sufficiency criteria, Davies changepoint test, logistic trend test, 3-state output logic | **High:** Verifies baseline gate engine |
| `test_baseline_estimator.py` | 9 | Pooled estimator, Wilson score CIs, status enumeration | **High:** Verifies estimation mathematics |
| `test_detector_threshold.py` | 23 | Fixed-threshold alerting, edge cases, count validation | **Medium:** Verifies threshold comparator |
| `test_validator.py` / `test_generator.py` | 28 | Schema checks, duplicate checks, distribution shapes | **Medium:** Ingestion rules verification |
| `test_external_ast_analysis.py` | 16 | AST schema validation, interpretable denominators, MIC separation | **High:** Informs DB schema constraints |
| `test_ncbi_metadata_recovery.py` | 52 | BioSample XML parsing, date normalization, provenance auditing | **Medium:** External feed parser testing |
| `test_integrated_pipeline.py` | 8 | Multi-strategy orchestration, operational timings | **Medium:** Informs application workflow |
| `test_integrated_evaluator.py` | 8 | Ground truth evaluation, delay, sensitivity | **Low:** Research harness verification |
| `test_stress_scenarios.py` | 16 | Scenario generation integrity | **Low:** Demo generator verification |
| `test_evaluator.py` | 64 | Legacy evaluator assertions | **Low:** Historical regression |
| `test_audit_milestone_5_1.py` | 4 | Contamination sensitivity regression | **Low:** Research audit regression |
| **Total Test Count** | **269** | **All 269 tests passing in ~11.5 seconds** | **Solid foundation for refactoring** |

---

## 5. Architectural Component Classification

Based on this audit, repository components are classified into six distinct architectural categories:

```
+----------------------------------------------------------------------------------------------------+
|                               AMR SENTINEL COMPONENT CLASSIFICATION                                |
+----------------------------------------------------------------------------------------------------+
| 1. CORE STATISTICAL KERNEL (Reuse Untouched in Production Engine)                                  |
|    - src/detector_cusum.py        : CUSUMDetector, CUSUMDetectorConfig                             |
|    - src/baseline_integrity.py    : BaselineIntegrityEngine, BaselineIntegrityConfig               |
|    - src/baseline_estimator.py    : BaselineResult, BaselineStatus, WilsonScoreInterval            |
|    - src/detector_threshold.py    : FixedThresholdDetector, ThresholdDetectorConfig                |
+----------------------------------------------------------------------------------------------------+
| 2. INGESTION & DATA VALIDATION SERVICES (Adapt into Application Services)                          |
|    - src/validator.py             : DataValidator business rules -> Pydantic & SQLAlchemy checks   |
|    - src/external_ast_analysis.py : AST validation, MIC/disk rules -> Ingestion service logic     |
+----------------------------------------------------------------------------------------------------+
| 3. PIPELINE ORCHESTRATION (Refactor into Application Layer Services)                               |
|    - src/integrated_pipeline.py   : Refactor into BaselineService and SurveillanceService          |
+----------------------------------------------------------------------------------------------------+
| 4. DEMO & SYNTHETIC DATA FIXTURES (Retain for Testing, Seeding, and Demos)                         |
|    - src/generator.py             : Database seeder for demo facilities and longitudinal histories |
|    - src/stress_scenarios.py      : Scenario templates for load testing and demo simulations       |
+----------------------------------------------------------------------------------------------------+
| 5. RESEARCH HARNESSES & BENCHMARKS (Preserve as Frozen Research Code)                              |
|    - src/evaluator.py, src/integrated_evaluator.py : Post-hoc ground-truth evaluators             |
|    - experiments/*.py (10 scripts) : Frozen milestone execution scripts                            |
+----------------------------------------------------------------------------------------------------+
| 6. SCIENTIFIC EVIDENCE & RESULTS (Retain as Supporting Documentation)                              |
|    - experiments/results/ (Milestones 1 - 8.6) : Complete research record and evidence base        |
+----------------------------------------------------------------------------------------------------+
```

---

## 6. Audit Conclusion and Next Steps

The existing AMR Sentinel codebase possesses an exceptionally clean, well-tested core statistical kernel. The algorithms for binomial CUSUM detection and Phase I baseline integrity gating are mature, modular, fully covered by automated regression tests, and completely decoupled from simulation ground truth.

**Primary architectural task for Milestone 9:**  
Do **not** rewrite the statistical engines. Instead, build an enterprise application envelope around them:
1. Wrap the core statistical algorithms in clean domain and application service interfaces.
2. Build a relational persistence layer (PostgreSQL + SQLAlchemy + Alembic) to store laboratory profiles, AST observations, baseline assessments, and surveillance alerts.
3. Expose REST API endpoints (FastAPI + Pydantic) to ingest AST records, trigger baseline assessments, execute sequential detection runs, and serve surveillance summaries.
