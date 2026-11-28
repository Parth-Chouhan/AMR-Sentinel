# AMR Sentinel

> **All data in this repository is entirely synthetic and generated programmatically.
> No real patient records, clinical specimens, or identifiable health data are used or implied.**

---

## Project Goal

AMR Sentinel investigates whether a data-quality-aware, uncertainty-calibrated surveillance engine can detect simulated changes in antimicrobial resistance (AMR) patterns more reliably than simple baseline methods when laboratory sample sizes vary and reports may be missing or delayed.

This repository delivers:
- **Milestone 1: Data Generation Foundation** (synthetic AMR surveillance data generator & validator)
- **Milestone 2: Fixed-Threshold Baseline Detector** (naive point-in-time thresholding benchmark)
- **Milestone 3: Rigorous Evaluation Framework & CUSUM Engine** (binomial likelihood-ratio CUSUM change detector, multi-seed comparative evaluation)
- **Milestone 4: CUSUM Robustness & Stress Testing** (gradual ramps, calibration contamination, volume heterogeneity, systematic MNAR missingness, and delta sensitivity analysis)
- **Milestone 5: Baseline Integrity and Calibration Engine** (statistical historical validation, completeness screening, weighted logistic trend detection, profile likelihood-ratio change-point testing, and Wilson score uncertainty intervals)
- **Milestone 5.1: Scientific and Statistical Audit** (Bonferroni multiple-testing correction for change-point scan, analytical Fisher information for trend standard errors, expanded contamination sensitivity grid, strict baseline mode, false review analysis — 230 tests passing)
- **Milestone 6: End-to-End Integrated Research Evaluation Framework** (paired multi-strategy benchmarking across 15 scenarios and 30 independent evaluation seeds, comparing Fixed-Threshold, Unscreened CUSUM, Integrity-Gated CUSUM, and Review Override arms — 240 tests passing)
- **Milestone 7: External AST Evidence Ingestion** (NCBI AST real-world descriptive analysis and metadata recovery)
- **Milestone 8: Research Problem Formulation, Gap Analysis & Academic Synthesis** (269 research tests passing)
- **Milestone 9: Full-Stack Software Product Transition**
  - **Milestone 9.1: Software Architecture Audit** (modular monolith architecture specification, multi-tenant DB schema design, API contract definition)
  - **Milestone 9.2: Backend Application Foundation and Persistence Setup** (FastAPI, SQLAlchemy 2.0 async, Alembic migrations, PostgreSQL/SQLite persistence, JWT authentication & RBAC — 292 tests passing)
  - **Milestone 9.3: AST Data Ingestion and Laboratory Data Management** (multi-tenant laboratory management, microbiology reference dictionaries, CSV/JSON AST batch ingestion, row-level validation feedback, denominator-safeguarded monthly aggregation — 313 tests passing)
  - **Milestone 9.4: Statistical Detection Engine Integration** (Phase I baseline integrity assessment, Phase II prospective CUSUM surveillance, alert lifecycle management, baseline eligibility gating with override controls — 339 tests passing)
  - **Milestone 9.5: Backend Integration, PostgreSQL Verification & Reliability Hardening** (PostgreSQL 18 live integration, Alembic migration cycle verification, transaction rollback safeguards, full 19-step end-to-end API surveillance workflow, comprehensive negative scenario testing, concurrency/idempotency hardening, atomic upserts, alert state machine, security & API reliability audit, HTTP security headers, and multi-tenant IDOR protection — 400 total tests passing [359 SQLite + 41 PostgreSQL])

---

## Project Structure

```
amr-sentinel/
  data/synthetic/                        # Generated synthetic datasets & evaluation outputs
    observations_stable.csv              # Observations without ground truth (stable)
    observations_shift.csv               # Observations without ground truth (sustained shift)
    metadata_stable.json                 # Ground-truth simulation parameters (stable)
    metadata_shift.json                  # Ground-truth simulation parameters (sustained shift)
    baseline_stable.csv                  # Milestone 5 Scenario 1 export
    baseline_gradual_contamination.csv   # Milestone 5 Scenario 2 export
    baseline_abrupt_contamination.csv    # Milestone 5 Scenario 3 export
    baseline_low_volume.csv              # Milestone 5 Scenario 5 export
    baseline_missing.csv                 # Milestone 5 Scenario 6 export
    detection_results_stable.csv         # Fixed-threshold results (stable)
    detection_results_shift.csv          # Fixed-threshold results (sustained shift)
    cusum_detection_results_stable.csv   # CUSUM scored records (stable)
    cusum_detection_results_shift.csv    # CUSUM scored records (sustained shift)
    comparison_results.csv               # Flat tabular metrics for baseline vs CUSUM
    comparison_summary.txt               # Head-to-head comparison report
    comparison_plot.png                  # Comparative performance visual
    stress_test_gradual.csv              # Stress Test 1: Gradual ramp metrics
    stress_test_calibration.csv          # Stress Test 2: Calibration contamination metrics
    stress_test_sample_size.csv          # Stress Test 3: Volume tiering metrics
    stress_test_systematic_missing.csv   # Stress Test 4: Systematic MNAR metrics
    stress_test_delta_sensitivity.csv    # Stress Test 5: Ground-truth delta metrics
    robustness_summary.txt               # Milestone 4 Comprehensive Robustness Report
    stress_plot_gradual.png              # Visual: Gradual shift delay & sensitivity
    stress_plot_calibration.png          # Visual: Calibration bias & sensitivity drop
    stress_plot_sample_size.png          # Visual: Performance by volume tier
    stress_plot_systematic_missing.png   # Visual: MNAR coverage & delay
    stress_plot_delta_sensitivity.png    # Visual: Sensitivity across shift deltas
  experiments/results/                   # Milestone 5 Baseline Integrity Outputs
    baseline_validation_summary.csv      # Laboratory-level validation diagnostics
    baseline_acceptance_summary.csv      # Acceptance, Review, Rejection rates by scenario
    baseline_estimation_summary.csv      # Parameter bias, MAE, and Wilson CI coverage
    baseline_cusum_impact.csv            # Gating impact preventing corrupted baselines
    baseline_validation_plot.png         # 4-panel figure: Acceptance, Bias, CI, Safeguards
    baseline_integrity_report.txt        # Comprehensive synthesis report
    contamination_sensitivity_grid.csv   # Milestone 5.1: Expanded contamination sensitivity matrix
    contamination_sensitivity_plot.png   # Milestone 5.1: Contamination interception heatmaps
    milestone_5_1_audit_report.md        # Milestone 5.1: Scientific audit report
    milestone_6/                         # Milestone 6: Integrated Evaluation Outputs
      integrated_run_metadata.json       # Pipeline run configuration & seed metadata
      baseline_performance.csv           # Baseline integrity metrics across 450 runs
      detection_performance.csv          # Detection metrics across 1800 strategy runs
      coverage_performance.csv           # Monitoring coverage across all strategies
      operational_performance.csv        # Execution timing & computational resource use
      paired_strategy_comparison.csv     # Paired seed-level comparison matrix
      scenario_summary.csv               # Aggregated scenario metrics with 95% CIs
      seed_level_results.csv             # Full seed-level evaluation records
      integrated_evaluation_report.md    # Comprehensive synthesis research report
      plot_1_baseline_status_distribution.png
      plot_2_shift_sensitivity_comparison.png
      plot_3_false_alarm_rate_comparison.png
      plot_4_detection_delay_comparison.png
      plot_5_monitoring_coverage_comparison.png
      plot_6_baseline_estimation_error.png
      plot_7_missingness_impact.png
      plot_8_sample_volume_impact.png
      plot_9_sensitivity_vs_coverage_tradeoff.png
      plot_10_paired_seed_comparison.png
  src/
    generator.py                         # SyntheticAMRGenerator — reproducible data generation
    stress_scenarios.py                  # Stress testing scenario generators (ramps, MNAR, tiers)
    validator.py                         # DataValidator — post-hoc integrity checks
    detector_threshold.py                # FixedThresholdDetector — naive baseline detector
    detector_cusum.py                    # CUSUMDetector — laboratory-specific binomial CUSUM
    baseline_estimator.py                # BaselineResult & WilsonScoreInterval calculations
    baseline_integrity.py                # BaselineIntegrityEngine — trends, change-points, status
    evaluator.py                         # DetectorEvaluator — post-hoc ground-truth comparison
    integrated_pipeline.py               # IntegratedSurveillancePipeline — 4-strategy orchestrator
    integrated_evaluator.py              # IntegratedEvaluator — unified post-hoc evaluation
  experiments/
    generate_dataset.py                  # Reproduce canonical synthetic datasets
    run_threshold_detector.py            # Execute fixed-threshold detection experiment
    run_evaluation.py                    # Execute fixed-threshold evaluation framework
    run_cusum_comparison.py              # Execute head-to-head detector comparison
    run_stress_testing.py                # Execute all 5 stress testing experiments
    run_baseline_validation.py           # Execute Milestone 5 Baseline Integrity suite
    run_contamination_sensitivity.py     # Execute Milestone 5.1 contamination sensitivity grid
    run_integrated_evaluation.py         # Execute Milestone 6 Integrated Evaluation suite (450 runs)
  tests/
    test_generator.py                    # Generator & schema test suite (53 tests)
    test_stress_scenarios.py             # Stress generator test suite (9 tests)
    test_detector_threshold.py           # Threshold detector test suite (48 tests)
    test_detector_cusum.py               # CUSUM detector test suite (36 tests)
    test_baseline_estimator.py           # Wilson CI & baseline result tests (5 tests)
    test_baseline_integrity.py           # Trend/change-point/integrity engine tests (15 tests)
    test_evaluator.py                    # Evaluator & metric test suite (59 tests)
    test_audit_milestone_5_1.py          # Milestone 5.1 audit tests (5 tests)
    test_integrated_pipeline.py          # Milestone 6 integrated pipeline tests (6 tests)
    test_integrated_evaluator.py         # Milestone 6 integrated evaluator tests (4 tests)
  requirements.txt
  README.md
```

---

## Baseline Integrity & Calibration Engine (Milestone 5)

The Baseline Integrity Engine resolves the critical vulnerability uncovered in Milestone 4: **calibration contamination**. In standard surveillance pipelines, changes occurring during historical calibration elevate baseline estimates ($p_0$), blinding downstream sequential detectors. The engine statistically audits calibration data before baseline adoption.

### 1. Statistical Methodology

1. **Pooled Baseline & Wilson Score Interval**:
   $$p_0 = \frac{\sum_{t \in \text{calib}} r_{i}(t)}{\sum_{t \in \text{calib}} n_{i}(t)}$$
   Uncertainty is quantified using 95% Wilson score confidence intervals (not exact Clopper-Pearson), accommodating boundary probabilities ($p \to 0$ or $1$) without normal approximation breakdown.
2. **Weighted Binomial Logistic Regression (Trend Test)**:
   $$\text{logit}(p_t) = \beta_0 + \beta_1 \cdot t, \quad \text{weighted by } n_t$$
   Maximum-likelihood estimation via Fisher scoring identifies monotonic upward or downward trends ($\alpha = 0.05$).
3. **Profile Likelihood-Ratio Change-Point Screening**:
   Scans candidate split months $\tau \in [1, T-2]$ comparing $H_0: p_1 = p_2$ against $H_1: p_1 \ne p_2$:
   $$\text{LRT} = 2 \left( \ell(\hat{p}_1, \hat{p}_2) - \ell(\hat{p}_{\text{pool}}) \right) \sim \chi^2_1$$
   Bonferroni-adjusted for $M = K-3$ candidate split points: $p_{\text{adj}} = \min(1, M \cdot p_{\text{raw}})$.
4. **Data Completeness & Volume Sufficiency**:
   - Enforces minimum valid observations ($\ge 6$ of 12 months) and minimum coverage ($\ge 75\%$).
   - Flags small-sample uncertainty when pooled tested count $< 100$ or CI width $> 0.25$.

### 2. Status Decision Rules

- **`ACCEPTED`**: Clean, stationary calibration period with $\ge 75\%$ coverage, $\ge 100$ isolates, no statistically significant trend ($\alpha=0.05$), and no detected abrupt change point ($\alpha=0.05$). Approved for automated CUSUM monitoring.
- **`REVIEW`**: Statistically ambiguous series exhibiting significant increasing/decreasing trends, detected historical shifts, low sample volume, or wide confidence intervals. Diagnostic baselines are computed but prohibited from initializing automated CUSUM monitoring without human review.
- **`REJECTED`**: Insufficient observations ($<6$ months), coverage $<75\%$, zero tested isolates, duplicate calendar records, or structural data corruption. Baseline estimation is suppressed.

---

## Experimental Validation Findings

Evaluated across 8 historical calibration conditions across 5 independent random seeds (`[42, 7, 13, 99, 123]`):

| Historical Scenario | Acceptance Rate | Review Rate | Rejection Rate | Baseline Estimation Bias | Surveillance Outcome |
|---|---|---|---|---|---|
| **1. Stable Baseline** | **98.0%** | 2.0% | 0.0% | $+0.0005$ (MAE: 0.0067) | Clean baselines admitted to CUSUM |
| **2. Gradual Contamination** | 2.0% | **98.0%** | 0.0% | $+0.0659$ (MAE: 0.0659) | **98% intercepted** by trend test |
| **3. Abrupt Shift at m=5** | **0.0%** | **100.0%** | 0.0% | $+0.0869$ (MAE: 0.0869) | **100% intercepted** by change-point scan |
| **4. High Volume Variance** | 90.0% | 10.0% | 0.0% | $-0.0000$ (MAE: 0.0173) | Noisy series flagged for review |
| **5. Low Volume ($\mu=15$)** | 70.0% | 30.0% | 0.0% | $+0.0006$ (MAE: 0.0280) | Small sample uncertainty flagged |
| **6. Missing Historical Data (25%)** | 64.0% | 4.0% | 32.0% | $+0.0009$ (MAE: 0.0077) | Low coverage series rejected |
| **7. Short History (5 Months)** | **0.0%** | 0.0% | **100.0%** | N/A (all rejected) | Hard threshold enforced |

---

## Reproduce Experiments

### 1. Run Baseline Integrity & Calibration Suite
```bash
python experiments/run_baseline_validation.py
```
Outputs tabular summaries and multi-panel figures in `experiments/results/` and scenario datasets in `data/synthetic/`.

### 2. Run Stress Testing Suite
```bash
python experiments/run_stress_testing.py
```

### 3. Run Milestone 6 Integrated Evaluation Suite (450 paired runs)
```bash
python experiments/run_integrated_evaluation.py
```
Outputs tabular summaries and 10 plots in `experiments/results/milestone_6/`.

### 4. Run Automated Tests
```bash
pytest tests/ -v
```
**400 tests passing** across 25 test suites:
- Research & Statistical Engine (269 tests):
  - `tests/test_generator.py` (53 tests)
  - `tests/test_stress_scenarios.py` (9 tests)
  - `tests/test_detector_threshold.py` (48 tests)
  - `tests/test_detector_cusum.py` (36 tests)
  - `tests/test_baseline_estimator.py` (5 tests)
  - `tests/test_baseline_integrity.py` (15 tests)
  - `tests/test_evaluator.py` (59 tests)
  - `tests/test_audit_milestone_5_1.py` (5 tests)
  - `tests/test_integrated_pipeline.py` (6 tests)
  - `tests/test_integrated_evaluator.py` (4 tests)
  - `tests/test_ncbi_metadata_recovery.py` (7 tests)
  - `tests/test_external_ast_analysis.py` (22 tests)
- Backend Application & Persistence (44 tests):
  - `tests/backend/test_health.py` (3 tests)
  - `tests/backend/test_models.py` (5 tests)
  - `tests/backend/test_auth.py` (8 tests)
  - `tests/backend/test_users.py` (7 tests)
  - `tests/backend/test_laboratories.py` (5 tests)
  - `tests/backend/test_references.py` (1 test)
  - `tests/backend/test_ast_models.py` (5 tests)
  - `tests/backend/test_ast_ingestion.py` (8 tests)
  - `tests/backend/test_monthly_aggregation.py` (2 tests)
- Backend Integration & Surveillance Pipeline (26 tests):
  - `tests/backend/test_baseline_assessment.py`
  - `tests/backend/test_surveillance_monitoring.py`
  - `tests/backend/test_alert_lifecycle.py`
- Backend Security & API Reliability (20 tests):
  - `tests/backend/test_security_audit.py` (20 tests)
- PostgreSQL Integration, Concurrency & Security (41 tests):
  - `tests/postgres/test_postgres_lifecycle.py` (11 tests)
  - `tests/postgres/test_postgres_e2e_workflow.py` (1 test)
  - `tests/postgres/test_postgres_negative_scenarios.py` (9 tests)
  - `tests/postgres/test_postgres_transactions.py` (4 tests)
  - `tests/postgres/test_postgres_concurrency.py` (8 tests)
  - `tests/postgres/test_postgres_security.py` (7 tests)

---

## Backend Application Platform (Milestones 9.1 – 9.3)

AMR Sentinel is packaged as a modular monolith backend powered by **FastAPI**, **SQLAlchemy 2.0 (async)**, **Pydantic v2**, and **Alembic**.

### Technology Stack
- **API Framework**: FastAPI with OpenAPI 3.1 & Swagger UI docs.
- **ORM & Data Layer**: SQLAlchemy 2.0 with asynchronous engine (`asyncpg` for PostgreSQL, `aiosqlite` for SQLite testing).
- **Database Migrations**: Alembic.
- **Authentication & Security**: Passwords hashed with `bcrypt`, JWT access tokens encoded/decoded via `pyjwt[crypto]`, role-based access control (RBAC).
- **Surveillance & AST Data Ingestion**: Batch JSON & CSV upload engine, row-level validation feedback, strictly typed measurement preservation, and epidemiological denominator-safe monthly aggregation.

### Quick Start Guide

#### 1. Environment Configuration
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Ensure required settings such as `DATABASE_URL`, `DATABASE_SYNC_URL`, and `SECRET_KEY` are configured.

#### 2. Apply Database Migrations
Run Alembic migrations to create the core schema (`organizations`, `users`, `laboratories`, `laboratory_memberships`, `organisms`, `antibiotics`, `testing_methods`, `testing_standards`, `ast_ingestion_jobs`, `ast_observations`, `monthly_ast_aggregates`):
```bash
alembic upgrade head
```

#### 3. Seed Local Development Accounts
Set local development passwords via environment variables and run the idempotent seed script (never reuse local development passwords in production):
```powershell
$env:AMR_DEV_ADMIN_PASSWORD = "your-local-admin-password"
$env:AMR_DEV_DIRECTOR_PASSWORD = "your-local-director-password"

.\.venv\Scripts\python.exe -m scripts.seed_dev
```
To target the PostgreSQL database configured in `TEST_DATABASE_URL`, pass `--postgres`.

#### 4. Launch Development Server
Start the Uvicorn ASGI server with live reloading:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Interactive API documentation will be available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

#### 4. API Endpoints Overview
- **System**:
  - `GET /`: Platform metadata, active environment, and documentation links.
  - `GET /api/v1/health`: System health probe verifying database connectivity (never leaks credentials on failure).
- **Authentication & Users**:
  - `POST /api/v1/auth/login`: Issue JWT Bearer access token from email and password.
  - `GET /api/v1/users/me`: Return authenticated user profile and assigned laboratory memberships.
- **Laboratory Management**:
  - `GET /api/v1/laboratories`: List laboratories for the current user's organization.
  - `POST /api/v1/laboratories`: Register a new diagnostic testing laboratory (restricted to admin/director roles).
  - `GET /api/v1/laboratories/{id}`: Detailed laboratory information (enforces multi-tenant organization boundary).
  - `PATCH /api/v1/laboratories/{id}`: Update laboratory profile and metadata.
- **Microbiology Reference Dictionaries**:
  - `GET /api/v1/references/organisms`: Standardized taxonomy dictionary with search and group filtering.
  - `GET /api/v1/references/antibiotics`: Antimicrobial agent dictionary with drug class filtering.
  - `GET /api/v1/references/testing-methods`: AST platforms and instruments (Vitek 2, Sensititre, Kirby-Bauer, etc.).
  - `GET /api/v1/references/testing-standards`: Clinical breakpoint standards (CLSI, EUCAST).
- **AST Data Ingestion & Surveillance**:
  - `POST /api/v1/ast/observations/batch`: Batch upload observations in JSON format.
  - `POST /api/v1/ast/observations/upload`: Multipart CSV/JSON file upload with row-level validation feedback.
  - `GET /api/v1/ast/observations`: Query paginated AST observations with bug-drug and phenotype filters.
  - `GET /api/v1/ast/observations/{id}`: Inspect single observation with full provenance.
  - `GET /api/v1/ast/ingestion-jobs/{id}`: Status and error report for an ingestion batch.
- **Monthly Surveillance Aggregates**:
  - `POST /api/v1/ast/aggregates/compute`: Trigger monthly surveillance aggregation for a facility.
  - `GET /api/v1/ast/aggregates`: Query pre-aggregated monthly streams for sequential CUSUM monitoring.

#### 5. AST CSV Upload Specification
The ingestion engine accepts tabular CSV files adhering to the following schema:

| Column Header | Type | Required | Description / Validation Rules |
| :--- | :--- | :--- | :--- |
| `laboratory_code` | String | Optional* | Facility identifier (resolved if `laboratory_id` is supplied in upload form). |
| `isolate_id` | String | Optional | Laboratory isolate or specimen identifier. |
| `organism` | String | **Required** | Scientific name (e.g., `Klebsiella pneumoniae`, `Escherichia coli`). |
| `antibiotic` | String | **Required** | Drug name or standard code (e.g., `Meropenem`, `MEM`, `Ciprofloxacin`). |
| `collection_date` | String | **Required** | Collection date formatted as `YYYY-MM-DD`, `YYYY-MM`, or `YYYY`. |
| `collection_date_precision` | String | Optional | Explicit precision (`DAY`, `YEAR_MONTH`, `YEAR`). Inferred if omitted. |
| `test_date` | String | Optional | AST testing date (`YYYY-MM-DD`). |
| `measurement_sign` | String | Optional | Measurement modifier (`<=`, `==`, `>=`, `<`, `>`). |
| `mic_value_mg_l` | Float | Optional | Quantitative MIC in mg/L (broth/agar dilution only). **Must be > 0**. |
| `disk_zone_diameter_mm` | Float | Optional | Quantitative zone diameter in mm (disk diffusion only). **Must be >= 6.0**. |
| `raw_phenotype` | String | **Required** | Qualitative interpretation (`SUSCEPTIBLE`, `INTERMEDIATE`, `RESISTANT`, `NOT_DEFINED`). |
| `testing_method` | String | Optional | Platform or instrument (e.g., `Vitek 2`, `Sensititre`, `Kirby-Bauer`). |
| `testing_standard` | String | Optional | Breakpoint interpretation standard (e.g., `EUCAST`, `CLSI`). |
| `standard_version` | String | Optional | Edition or version (e.g., `v13.0`, `M100-S33`). |
| `vendor` | String | Optional | Manufacturer or assay vendor. |
| `source_record_id` | String | Optional | Unique identifier in external laboratory information system (LIS). |

#### 6. Epidemiological & Ingestion Safeguards
- **Strict Separation of Quantitative AST Measurements**: MIC (mg/L) and disk diffusion zone diameter (mm) are stored in distinct typed database columns. Under no circumstances are they merged or converted into one another.
- **Preservation of Raw Phenotypes**: Raw source-reported phenotypes are preserved verbatim. The platform does not apply arbitrary breakpoint heuristics to overwrite laboratory interpretations.
- **Date Precision Isolation**: Observations with year-only collection dates (`YEAR` precision) are preserved in transactional storage but **strictly excluded** from monthly aggregation rollups to prevent artificial clustering into arbitrary months.
- **Denominator Protection**: Isolates with `NOT_DEFINED` or uninterpretable phenotypes are excluded from the resistance denominator ($n_t = s_t + i_t + r_t$) to avoid deflating true resistance proportions.
- **Duplicate De-biasing**: Isolate-level duplicates are flagged (`is_epidemiological_duplicate = True`) and excluded from monthly aggregates to prevent repeat-testing bias.
- **Row-Level Validation Feedback**: The ingestion service never silently drops invalid rows. Each rejected row is reported with row index, invalid field, and rejection reason.

#### 7. Example CSV Upload via cURL
A sample synthetic dataset is provided in `data/synthetic/ast_upload_example.csv`:
```bash
curl -X POST "http://localhost:8000/api/v1/ast/observations/upload" \
  -H "Authorization: Bearer <YOUR_JWT_TOKEN>" \
  -F "laboratory_id=8a7c2e34-5b6d-4f12-9c3a-8b1e0f2d4a5b" \
  -F "file=@data/synthetic/ast_upload_example.csv"
```


---

## Milestone 9.4: Statistical Detection Engine Integration

### Overview

Milestone 9.4 connects the validated research statistical modules (src/baseline_integrity.py, src/detector_cusum.py) to the FastAPI backend, enabling end-to-end baseline assessment and prospective CUSUM surveillance through REST API endpoints with full database persistence.

> **Non-clinical scope**: AMR Sentinel processes synthetic data only. It is not validated on real longitudinal laboratory data and is not intended for clinical or prescribing decisions.

### Phase I — Baseline Integrity Assessment

The BaselineAssessmentService calls BaselineIntegrityEngine.evaluate_laboratory() with the correct argument signature (lab_id: str, lab_obs: pd.DataFrame). It builds a 12-row calibration DataFrame (YYYY-MM months → sequential integer month indices 0–11) from persisted MonthlyASTAggregate records, encoding missing months as NaN rows.

**Classification logic (from src/baseline_integrity.py):**
- **ACCEPTED**: ≥ 6 valid months, ≥ 75% coverage, ≥ 100 pooled tested isolates, no significant trend (α=0.05), no detected change point (α=0.05, Bonferroni-corrected).
- **REVIEW**: Statistically ambiguous — triggered by: significant increasing/decreasing trend, detected change point, low sample volume (< 100 isolates), or wide Wilson CI (> 0.25). Baseline is estimated but monitoring is prohibited without override.
- **REJECTED**: Structural failure — < 6 valid months, < 75% coverage, zero total tested, or duplicate calendar month records. Baseline is not estimated.

**Key distinction**: Low volume (< 100 isolates) triggers REVIEW (not REJECTED) because all 12 months may be valid. REJECTED requires a structural completeness failure.

### Phase II — Prospective CUSUM Monitoring

The SurveillanceMonitoringService enforces strict baseline eligibility gating:
- REJECTED baselines → HTTP 400, never overrideable.
- REVIEW baselines without approved override → HTTP 400.
- REVIEW + is_override_approved=True → monitoring proceeds.
- ACCEPTED baselines → monitoring proceeds immediately.

**Frozen detector parameters** (src/detector_cusum.py):
- delta = 0.10 (target absolute resistance increase)
- h = 8.0 (alarm decision threshold, S_t ≥ h → alert)
- calibration_months = 12

**Missing month handling**: 
_tested=0 rows are passed to the detector (not NaN), which correctly carries the CUSUM score S_t forward unchanged (disposition="invalid"), no alert raised.

### Override Controls

Only GLOBAL_ADMIN, NETWORK_EPIDEMIOLOGIST, and LAB_DIRECTOR roles may approve REVIEW overrides. Each override records: override_approved_by_user_id, override_timestamp, override_justification, is_research_override.

### Alert Lifecycle States

| State | Transition Rules |
|:------|:----------------|
| NEW | Initial state for all threshold-crossing alerts |
| ACKNOWLEDGED | Records cknowledged_by_user_id + cknowledged_at |
| UNDER_INVESTIGATION | Accepts investigation notes |
| RESOLVED | Records 
esolved_by_user_id + 
esolved_at |
| DISMISSED | Requires non-empty dismissal_reason (HTTP 400 if absent) |

### New API Endpoints (Milestone 9.4)

| Method | Path | Description |
|:-------|:-----|:------------|
| POST | /api/v1/baselines/assess | Run Phase I baseline integrity assessment |
| GET | /api/v1/baselines | List baseline assessments for a laboratory |
| GET | /api/v1/baselines/{id} | Get baseline assessment details |
| POST | /api/v1/baselines/{id}/override | Approve REVIEW override (authorized roles only) |
| POST | /api/v1/detection/execute | Execute Phase II CUSUM detection run |
| GET | /api/v1/detection/runs | List detection runs for a laboratory |
| GET | /api/v1/detection/runs/{run_id} | Get detection run details |
| GET | /api/v1/alerts | List alerts (filterable by status, organism, antibiotic) |
| GET | /api/v1/alerts/{alert_id} | Get alert details |
| PATCH | /api/v1/alerts/{alert_id}/status | Update alert lifecycle status |

### Alembic Migration Chain

```
108ca3a075ba → initial schema
9f9a4c58217f → AST observation and aggregate models
fff87ee0bf8c → baseline_assessments, detection_runs, surveillance_alerts
c2c1c2494d83 → idempotency keys, concurrency indexes, alert stream month index
```

---

## Milestone 9.5 — PostgreSQL Verification & End-to-End Surveillance Workflow

Milestone 9.5 hardens the backend infrastructure and validates the complete surveillance pipeline against live PostgreSQL 18.

### Architecture & Reliability Highlights

1. **Dual-Dialect Compatibility**: Seamless support for SQLite (in-memory test isolation) and PostgreSQL 18 (production/integration), utilizing SQLAlchemy 2.0 with async drivers (`postgresql+asyncpg`) for API handlers and sync drivers (`postgresql+psycopg`) for Alembic migrations.
2. **Transactional Integrity & Rollback Safeguards**: All multi-step workflows (batch ingestion, aggregation, baseline assessment, CUSUM execution) execute inside atomic database transactions. Failures during batch operations roll back cleanly with zero partial record contamination.
3. **Savepoint-Isolated Testing**: Integration tests run within nested transactions (SAVEPOINTs) using `join_transaction_mode="create_savepoint"`, guaranteeing absolute test isolation and zero residual database artifacts between test cases.
4. **Full 19-Step End-to-End API Surveillance Pipeline**:
   - Step 1: JWT Authentication (`POST /api/v1/auth/login`)
   - Step 2: Laboratory Discovery & Verification (`GET /api/v1/laboratories/{id}`)
   - Step 3: AST Batch File Upload (`POST /api/v1/ast/observations/upload`)
   - Step 4: Ingestion Job Tracking (`GET /api/v1/ast/ingestion-jobs/{id}`)
   - Step 5: AST Observation Inspection & Clean MIC vs Disk Diffusion Separation
   - Step 6: Monthly Surveillance Aggregation (`POST /api/v1/ast/aggregates/compute`)
   - Step 7: Aggregate Retrieval & Denominator Verification (`GET /api/v1/ast/aggregates`)
   - Step 8: Historical Baseline Assessment (`POST /api/v1/baselines/assess`)
   - Step 9: Baseline Qualification Verification (`ACCEPTED` with Wilson Score 95% CIs)
   - Step 10: Epidemiological Review Override Execution (`POST /api/v1/baselines/{id}/override`)
   - Step 11: Prospective Monitoring Dataset Ingestion & Monthly Aggregation
   - Step 12: Sequential Binomial CUSUM Monitoring Execution (`POST /api/v1/detection/execute`, $\delta=0.10, h=8.0$)
   - Step 13: Detection Run Retrieval & Telemetry (`GET /api/v1/detection/runs/{id}`)
   - Step 14: Surveillance Alerts Retrieval (`GET /api/v1/alerts`)
   - Step 15: Statistical Alarm Evidence Verification ($S_t \ge h=8.0$)
   - Step 16: Alert Acknowledgment (`PATCH /api/v1/alerts/{id}/status` -> `ACKNOWLEDGED`)
   - Step 17: Epidemiological Investigation (`PATCH /api/v1/alerts/{id}/status` -> `UNDER_INVESTIGATION`)
   - Step 18: Alert Resolution & Dismissal (`PATCH /api/v1/alerts/{id}/status` -> `RESOLVED` / `DISMISSED`)
   - Step 19: Database Relational Consistency & Audit Trail Verification
5. **Comprehensive Negative Scenario Safeguards**:
   - Malformed/empty CSV upload -> HTTP 400 Bad Request
   - Missing required payload parameters -> HTTP 422 Unprocessable Entity
   - Unassigned technician laboratory access -> HTTP 403 Forbidden
   - Cross-organization tenant isolation -> HTTP 404 Not Found
   - Unauthorized role baseline override attempt -> HTTP 403 Forbidden
   - Detection execution on `REJECTED` baseline -> HTTP 400 Bad Request
   - Detection execution on unapproved `REVIEW` baseline -> HTTP 400 Bad Request
   - Alert dismissal without mandatory justification -> HTTP 400 Bad Request
   - Non-existent resource identifiers -> HTTP 404 Not Found

### Phase D — Concurrency, Idempotency & Duplicate Processing Protection

Phase D hardens every pipeline stage against concurrent requests, repeated operations, duplicate processing, and race conditions.

#### Idempotency Policies

| Operation | Mechanism | Behavior |
|:----------|:----------|:---------|
| AST CSV/JSON upload | `Idempotency-Key` HTTP header | If a completed job with matching `(laboratory_id, idempotency_key)` exists, the existing job is returned without re-processing. Without the header, uploads proceed normally with cross-batch epidemiological deduplication. |
| Monthly aggregation | Atomic `INSERT … ON CONFLICT DO UPDATE` | Dialect-aware upsert (PostgreSQL: constraint `uq_lab_bug_drug_month`; SQLite: index elements). Repeated aggregation safely overwrites with fresh counts. No partial states. |
| Baseline assessment | Calibration window match | If an assessment for the same `(lab, org, abx, start_month, end_month)` exists, it is returned unchanged (preserving override metadata). Pass `force_reassess=true` to create a fresh assessment. |
| CUSUM detection | Deterministic SHA-256 `execution_key` | Hash of `lab:org:abx:baseline_id:start:end:delta:h`. Identical requests return the existing completed `DetectionRun`. Different monitoring periods produce distinct keys and new runs. |
| Alert creation | Per-stream-month existence check | Before inserting a `SurveillanceAlert`, checks for an existing alert matching `(lab, org, abx, alert_month)`. Prevents duplicate alerts within a run while preserving legitimate alerts from later monitoring periods. |

#### Concurrency Controls

| Control | Scope | Mechanism |
|:--------|:------|:----------|
| Row-level locking | Alert status updates | `SELECT … FOR UPDATE` locks the alert row during `PATCH /alerts/{id}/status`, preventing lost updates from concurrent transitions. |
| Atomic upsert | Monthly aggregates | `ON CONFLICT DO UPDATE` eliminates the SELECT-then-INSERT/UPDATE race condition. |
| Deterministic execution keys | CUSUM detection runs | SHA-256 hash ensures identical logical requests resolve to the same completed run. |
| Cross-batch deduplication | AST ingestion | Pre-fetches existing `source_record_id` values and `(isolate, organism, antibiotic, date)` tuples from the database before processing, flagging repeats as `is_epidemiological_duplicate=True`. |

#### Alert Lifecycle State Machine

```
     NEW ──→ ACKNOWLEDGED ──→ UNDER_INVESTIGATION ──→ RESOLVED
      │           │                    │                  │
      │           ├─→ RESOLVED         ├─→ RESOLVED       ├─→ UNDER_INVESTIGATION
      │           └─→ DISMISSED        ├─→ DISMISSED      └─→ ACKNOWLEDGED
      ├─→ UNDER_INVESTIGATION          └─→ ACKNOWLEDGED
      ├─→ RESOLVED                              DISMISSED
      └─→ DISMISSED                               │
                                                   ├─→ UNDER_INVESTIGATION
                                                   └─→ ACKNOWLEDGED
```

- **DISMISSED** requires a non-empty `dismissal_reason` (HTTP 400 if absent).
- **ACKNOWLEDGED** records `acknowledged_by_user_id` and `acknowledged_at` (set once, preserved on subsequent transitions).
- **RESOLVED/DISMISSED** records `resolved_by_user_id` and `resolved_at`.
- Terminal states (`RESOLVED`/`DISMISSED`) may be reopened to `UNDER_INVESTIGATION` or `ACKNOWLEDGED`.

#### Database Changes (Migration `c2c1c2494d83`)

| Table | Change | Purpose |
|:------|:-------|:--------|
| `ast_ingestion_jobs` | Added `idempotency_key` column (String(64), nullable, indexed) | Upload-level idempotency |
| `detection_runs` | Added `execution_key` column (String(64), nullable, indexed) | CUSUM run-level idempotency |
| `baseline_assessments` | Added `idx_baselines_calib_window` composite index | Calibration window lookup |
| `surveillance_alerts` | Added `idx_alerts_stream_month` composite index | Per-alert deduplication check |

#### Known Limitations

1. **True multi-session CUSUM concurrency**: The execution_key idempotency check is not wrapped in a database-level advisory lock. Under extreme concurrency (multiple simultaneous first-time executions for the same key), a short window exists where two runs could proceed in parallel. In practice, the deterministic key ensures only the first committed result is reused.
2. **Cross-batch deduplication scope**: Deduplication pre-fetches existing records for the target laboratory. Very large laboratories with millions of historical observations may benefit from date-range scoping in future milestones.
3. **SQLAlchemy async session concurrency**: `asyncio.gather` with a shared async session causes `IllegalStateChangeError`. True concurrent database operations require separate connections/sessions.

### Phase E — Security & API Reliability Audit

Phase E performs a comprehensive security and reliability audit of the FastAPI backend, implementing defensive safeguards against authentication bypass, multi-tenant leakage, input overflows, and missing headers.

#### Security & Reliability Hardening

1. **JWT Authentication & Token Validation**:
   - Mandatory `exp` and `sub` claims enforced via `options={"require": ["exp", "sub"]}` in PyJWT decoding.
   - Algorithm-switching attacks strictly prevented (`algorithms=[settings.ALGORITHM]`).
   - Expired, forged, malformed, non-UUID, and missing tokens rejected with HTTP 401 Unauthorized.
   - Deactivated user accounts rejected with HTTP 403 Forbidden.
2. **Password Cryptography & Bcrypt Safety**:
   - Passwords truncated to 72 bytes prior to bcrypt hashing and verification, eliminating native bcrypt 4.x `ValueError` exceptions on oversized inputs.
   - Schema enforcement of 8–72 characters on user passwords.
3. **Production Secret Safeguards**:
   - Pydantic model validator prevents application startup in `APP_ENV=production` if `SECRET_KEY` is the default development key or fewer than 32 characters.
4. **HTTP Security Response Headers**:
   - Injected on all endpoints via ASGI middleware:
     - `X-Content-Type-Options: nosniff` (MIME sniffing prevention)
     - `X-Frame-Options: DENY` (clickjacking protection)
     - `X-XSS-Protection: 0` (modern standard)
     - `Referrer-Policy: strict-origin-when-cross-origin`
     - `Permissions-Policy: geolocation=(), camera=(), microphone=()`
     - `Strict-Transport-Security: max-age=31536000; includeSubDomains` (in production mode)
5. **Multi-Tenant Concealment & IDOR Prevention**:
   - Cross-organization queries and direct object requests (observations, ingestion jobs, baselines, detection runs, alerts) return HTTP 404 Not Found rather than 403, preventing cross-tenant resource enumeration.
6. **Input Boundaries & Query Pagination**:
   - `ASTBatchUploadRequest` enforces a maximum batch size of 5,000 observations.
   - Bounded string lengths on investigation notes (2,000 chars), dismissal reasons (1,000 chars), and override justifications (2,000 chars).
   - Safe pagination (`limit` default 50, max 500; `offset` default 0) applied to baseline and detection run listings.

### Running the Test Suites

```bash
# 1. Run the fast in-memory SQLite regression test suite (359 tests)
pytest -q

# 2. Run dedicated PostgreSQL integration, concurrency & security suite (41 tests)
pytest tests/postgres --postgres -v

# 3. Run the complete combined test suite (400 tests)
pytest --postgres -q
```
---

## Scientific Safeguards & Research Integrity

1. **Synthetic Data**: All observations are generated programmatically for algorithm stress testing.
2. **No Ground Truth Leakage**: Baselines, trends, and change points are computed strictly from observed aggregate counts (`lab_id, month, n_tested, n_resistant`). Simulation metadata is never accessed.
3. **Wilson Score Interval Assumption**: Assumes independent Bernoulli trials; intervals do not capture clustering or overdispersion.
4. **REVIEW Interpretation**: REVIEW status denotes statistical ambiguity, not definitive contamination. It is designed to prompt epidemiologist review.

---

*AMR Sentinel · Advanced Agentic Surveillance · Not for clinical use.*
