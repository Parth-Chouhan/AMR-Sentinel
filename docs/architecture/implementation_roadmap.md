# AMR Sentinel — Milestone 9.1
## Implementation Roadmap: Transitioning to Production Application

**Document:** `docs/architecture/implementation_roadmap.md`  
**Milestone:** 9.1 — Software Architecture Audit  
**Date:** November 2026  
**Status:** Completed  
**Execution Context:** Staged engineering roadmap for Milestone 9 (Backend) and Milestone 10 (Frontend).  

---

## 1. Roadmap Overview and Strategy

The transition of AMR Sentinel into a full-stack software application is planned across five targeted backend milestones (Milestones 9.2 through 9.6), followed by the frontend dashboard milestone (Milestone 10).

```
Milestone 9.1 (Audit & Design) [COMPLETE]
  └── Milestone 9.2: Backend Core & Persistence Foundation
        └── Milestone 9.3: Reference Data & AST Ingestion Service
              └── Milestone 9.4: Rollup Service & Detection Engine Integration
                    └── Milestone 9.5: Alert Lifecycle, Overrides & Audit Trail
                          └── Milestone 9.6: API Validation & End-to-End Testing
                                └── Milestone 10: Next.js Frontend Dashboard
```

---

## 2. Staged Milestone Breakdown

### Milestone 9.2: Backend Core & Persistence Foundation
**Objective:** Establish the foundational backend container, asynchronous database connection pool, Alembic migration pipeline, and security/authentication subsystem.
- **Tasks:**
  1. Initialize application package: `app/main.py`, `app/config.py` (Pydantic Settings).
  2. Configure SQLAlchemy 2.0 asynchronous engine and session factory (`app/infrastructure/database.py`).
  3. Define initial SQLAlchemy ORM models for core identity: `User`, `Organization`, `Laboratory`, `LaboratoryMembership`.
  4. Initialize Alembic migration environment (`alembic/`) and generate initial schema migration (`001_initial_core_schema.py`).
  5. Implement JWT authentication service, password hashing (Argon2 / bcrypt), and `/api/v1/auth/login` endpoint.
  6. Implement laboratory registration and management endpoints (`/api/v1/laboratories`).
  7. Establish automated testing harness for application endpoints using `pytest-asyncio` and SQLite/PostgreSQL test fixtures.
- **Deliverables:** Working FastAPI server, passing auth and laboratory CRUD tests, initial database migration.

---

### Milestone 9.3: Reference Taxonomy & AST Ingestion Engine
**Objective:** Implement standard microbiological reference dictionaries and the transactional isolate-level AST ingestion pipeline with strict data integrity validation.
- **Tasks:**
  1. Define SQLAlchemy models for `Organism`, `Antibiotic`, `TestingMethod`, `TestingStandard`, and `ASTObservation`.
  2. Implement reference data seeder populating standard organisms (*E. coli*, *K. pneumoniae*, etc.) and antibiotics (*Meropenem*, *Imipenem*, *Colistin*).
  3. Build `ASTIngestionService` supporting batch JSON and multipart CSV uploads (`/api/v1/ast/observations/batch`).
  4. Enforce strict AST validation rules:
     - Typed separation: `mic_value_mg_l` (numeric) vs `disk_zone_diameter_mm` (numeric).
     - Preservation of source-reported `raw_phenotype`.
     - Explicit `collection_date_precision` tracking (`DAY`, `YEAR_MONTH`, `YEAR`).
     - Isolate deduplication within a 30-day window per patient/laboratory.
  5. Implement query endpoints for isolate-level records with multi-parameter filtering.
- **Deliverables:** Database migration `002_ast_observations.py`, reference data catalogs, validated AST ingestion endpoints, batch upload unit tests.

---

### Milestone 9.4: Rollup Service & Statistical Detection Integration
**Objective:** Operationalize the mathematical surveillance kernel by connecting database aggregations to `src/baseline_integrity.py` and `src/detector_cusum.py`.
- **Tasks:**
  1. Implement `MonthlyAggregationService`: Computes monthly rollups `(n_tested, n_resistant)` from transactional `ast_observations` into `monthly_ast_aggregates`.
  2. Implement `BaselineAssessmentService`:
     - Queries 12-month historical calibration aggregates.
     - Adapts data into the DataFrame format required by `src/baseline_integrity.py`.
     - Invokes `BaselineIntegrityEngine.evaluate_all()`.
     - Persists `BaselineAssessment` entity with status `ACCEPTED`, `REVIEW`, or `REJECTED`.
  3. Implement `SurveillanceMonitoringService`:
     - Queries prospective monthly observation streams.
     - Enforces baseline eligibility gating (rejects unmonitored streams).
     - Initializes `CUSUMDetector` with baseline probability $\hat{p}_0$ and parameters $\delta=0.10, h=8.0$.
     - Accumulates sequential LLR scores with $Z=0$ on missing months.
     - Persists `DetectionRun` execution metadata.
  4. Expose REST endpoints: `/api/v1/baselines/assess` and `/api/v1/detection/execute`.
- **Deliverables:** Database migration `003_surveillance_aggregates.py`, integrated baseline assessment and CUSUM detection services, unit and integration tests verifying numerical equivalence with standalone engine.

---

### Milestone 9.5: Alert Lifecycle, Overrides & Audit Trail
**Objective:** Implement actionable alert management, the expert review override workflow for ambiguous baselines, and immutable audit logging.
- **Tasks:**
  1. Define SQLAlchemy models for `SurveillanceAlert` and `AuditEvent`.
  2. Connect CUSUM exceedance signals ($S_t \ge 8.0$) to automatic `SurveillanceAlert` generation with status `NEW`.
  3. Implement alert lifecycle management endpoints: `/api/v1/alerts`, `/api/v1/alerts/{id}/status` (`ACKNOWLEDGED`, `UNDER_INVESTIGATION`, `RESOLVED_OUTBREAK`, `FALSE_ALARM_ARTIFACT`).
  4. Implement the Strategy D Review Override endpoint: `/api/v1/baselines/{id}/override` allowing authorized epidemiologists to document clinical review and permit monitoring of `REVIEW` streams while upholding `REJECTED` exclusions.
  5. Implement `AuditService`: Captures user identity, timestamp, IP address, and payload diffs on sensitive state transitions.
  6. Implement surveillance dashboard summary endpoints: `/api/v1/surveillance/summary` and `/api/v1/surveillance/network-coverage`.
- **Deliverables:** Database migration `004_alerts_and_audit.py`, alert management endpoints, review override service, comprehensive audit logging tests.

---

### Milestone 9.6: End-to-End Application Testing & Validation
**Objective:** Execute full end-to-end integration tests, verify performance under load, and reproduce synthetic benchmark findings through the live REST API.
- **Tasks:**
  1. Build an end-to-end integration test suite that ingests synthetic benchmark datasets via API endpoints, triggers baseline qualification, runs detection, and verifies that output alert states match Milestone 6 ground truth.
  2. Execute performance and load testing: Verify sub-100 ms query latency for surveillance summaries and validate asynchronous handling of 50,000+ isolate batch uploads.
  3. Generate interactive OpenAPI / Swagger documentation (`/docs`) and developer setup guides.
  4. Finalize production Dockerfile and `docker-compose.yml` for unified local deployment (FastAPI app + PostgreSQL).
- **Deliverables:** Automated end-to-end test suite, Docker deployment assets, API performance verification report.

---

### Milestone 10: Next.js Frontend Dashboard (Preview)
**Objective:** Deliver an interactive, modern web application for infection control teams and laboratory directors.
- **Key Modules:**
  - **Surveillance Overview:** Network-wide monitoring coverage fraction, active alert summary cards, high-priority notifications.
  - **Interactive CUSUM Charts (Recharts):** Sequential timeline visualizing $S_t$ accumulation, decision threshold $h=8.0$, observed monthly resistance proportions ($r_t/n_t$), and historical baseline $\hat{p}_0$.
  - **Alert Management Inbox:** Filterable alert table with detail modals, investigation notes, and status transition actions.
  - **Baseline Eligibility Review Portal:** Visualizing Phase I changepoint and trend statistics, with auditable justification forms for `REVIEW` overrides.
  - **Data Ingestion Portal:** Drag-and-drop CSV/HL7 upload with immediate validation error reporting and batch progress bars.

---

## 3. Technical Risk Management Matrix

| Risk ID | Risk Description | Likelihood | Impact | Mitigation Strategy |
| :---: | :--- | :---: | :---: | :--- |
| **R1** | **Circular Dependency between App and Engine:** Application models accidentally leak into `src/` or vice versa. | Low | High | Strict boundary: `app.*` imports from `src.*`, but `src.*` never imports from `app.*`. Enforced by automated linter rule. |
| **R2** | **Numerical Divergence in Database Aggregations:** Rounding errors in SQL rollups cause slight discrepancies in CUSUM scores. | Low | High | Store exact integer counts ($n_{\text{tested}}, n_{\text{resistant}}$) in database; all floating-point probability and log-likelihood calculations remain strictly in Python NumPy/SciPy code. |
| **R3** | **Large Batch Ingestion Latency:** Uploading 100,000+ AST isolates blocks HTTP server threads. | Medium | Moderate | Enforce asynchronous background task processing for batches $> 1,000$ rows; return `202 Accepted` with a queryable job status ID. |
| **R4** | **Data Loss from Silent Phenotype Reinterpretation:** Ingestion service attempts to infer S/I/R from MIC without verified breakpoint version. | Low | Critical | Strict rule in schema and validation layer: Raw phenotype is stored verbatim as reported. Phenotype recalculation is explicitly barred without verified standard versions. |
| **R5** | **Conflation of Disk and MIC Metrics:** Users upload mixed datasets with zone diameters and MICs in the same field. | Medium | Critical | Schema enforces separate columns `mic_value_mg_l` and `disk_zone_diameter_mm` with mutual exclusion checks. Combined numeric inputs are rejected at the API validation layer. |
| **R6** | **Unmonitored Stream Blindness:** High rejection rate in baseline gate leaves facilities unmonitored without administrative visibility. | Medium | Moderate | Mandatory reporting of Monitoring Coverage Fraction ($C$) in all dashboard views, accompanied by explicit rejection reason summaries. |

---

## 4. Immediate Next Step: Milestone 9.2

The recommended first task for Milestone 9.2 is **Backend Application Foundation & Persistence Setup**:
1. Create `app/` package structure and install FastAPI, Pydantic, SQLAlchemy, Alembic, and PostgreSQL drivers.
2. Configure database connection pooling and Alembic migration scripts.
3. Define core models for `organizations`, `laboratories`, and `users`.
4. Implement `/api/v1/health` and `/api/v1/auth/login` to establish the verified application baseline.
