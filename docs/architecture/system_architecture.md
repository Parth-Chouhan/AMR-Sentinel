# AMR Sentinel — Milestone 9.1
## System Architecture Design: Modular Monolith Framework

**Document:** `docs/architecture/system_architecture.md`  
**Milestone:** 9.1 — Software Architecture Audit  
**Date:** November 2026  
**Status:** Completed  
**Target Technology Stack:**  
- **Backend:** Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (asyncio-ready), Alembic, PostgreSQL 15+.
- **Statistical Engine:** Existing verified NumPy/SciPy/Pandas implementation in `src/`.
- **Frontend (Milestone 10):** Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, Recharts.

---

## 1. Architectural Principles & System Boundary

AMR Sentinel is designed as an enterprise-grade **Modular Monolith**. It avoids premature microservice decomposition while maintaining strict internal boundaries across functional layers.

### Core Architectural Decisions:
1. **Modular Monolith over Microservices:** A single deployable backend application container with clear internal domain boundaries eliminates distributed transaction overhead, service-mesh complexity, and network latency between ingestion, aggregation, and statistical detection.
2. **Preservation of the Statistical Kernel:** The existing validated mathematical modules (`src/detector_cusum.py`, `src/baseline_integrity.py`, `src/baseline_estimator.py`) remain untouched as a pure statistical engine. Application code wraps these modules without altering internal mathematical logic.
3. **Strict Layered Dependency Inversion:** Dependencies flow strictly inwards. The API layer depends on the Application layer; the Application layer depends on the Domain layer; the Infrastructure layer implements interfaces defined by the Application and Domain layers. The statistical detection engine is treated as an autonomous domain service.
4. **Asynchronous Background Processing:** Long-running operations (such as batch ingestion of 50,000+ AST isolates or multi-facility CUSUM detection sweeps) execute asynchronously using background worker tasks, preventing HTTP request timeouts.

---

## 2. Layered Architecture Overview

```mermaid
graph TD
    subgraph Client ["Client Layer (Future Milestone 10)"]
        UI["Next.js Web Application<br/>(Dashboard, Charts, Review Overrides)"]
        CLI["Admin & Research CLI"]
    end

    subgraph API ["1. API Layer (FastAPI)"]
        RouterAuth["Auth & User Endpoints"]
        RouterLabs["Laboratory & Org Endpoints"]
        RouterAST["AST Ingestion & Query Endpoints"]
        RouterBaseline["Baseline Assessment Endpoints"]
        RouterDetection["Detection & Alert Endpoints"]
        RouterReporting["Surveillance Summary Endpoints"]
        AuthMiddleware["JWT Authentication & RBAC Middleware"]
    end

    subgraph Application ["2. Application Layer (Use Cases & Orchestration)"]
        IngestService["AST Ingestion Service<br/>(Batch validation, deduplication)"]
        AggService["Monthly Rollup Service<br/>(Aggregates isolates to lab-month counts)"]
        BaselineService["Baseline Assessment Service<br/>(History extraction, gate evaluation)"]
        SurveillanceService["Surveillance Monitoring Service<br/>(Sequential CUSUM orchestration)"]
        AlertService["Alert Management Service<br/>(Lifecycle, acknowledgment, review override)"]
        AuditService["Audit Trail Service<br/>(Immutable logging of decisions)"]
    end

    subgraph Domain ["3. Domain Layer"]
        DomainEntities["Entities & Value Objects<br/>(Lab, Organism, Antibiotic, Baseline, Alert)"]
        DomainInterfaces["Repository Interfaces<br/>(ILabRepository, IASTRepository, etc.)"]
    end

    subgraph Engine ["4. Statistical Detection Kernel (src/)"]
        IntegrityEngine["BaselineIntegrityEngine<br/>(Changepoint & Trend tests)"]
        CUSUMEngine["CUSUMDetector<br/>(Sequential LLR increments & h=8.0)"]
        Estimator["BaselineEstimator<br/>(Wilson CIs & pooled p0)"]
    end

    subgraph Infrastructure ["5. Infrastructure Layer"]
        DB["PostgreSQL Database<br/>(Relational store & indexes)"]
        ORM["SQLAlchemy 2.0 ORM & Repositories"]
        Migrations["Alembic Migrations"]
        TaskWorker["Background Worker<br/>(Async task execution)"]
    end

    UI --> RouterAuth
    UI --> RouterLabs
    UI --> RouterAST
    UI --> RouterBaseline
    UI --> RouterDetection
    UI --> RouterReporting

    CLI --> API

    API --> IngestService
    API --> AggService
    API --> BaselineService
    API --> SurveillanceService
    API --> AlertService
    API --> AuditService

    IngestService --> DomainEntities
    BaselineService --> IntegrityEngine
    BaselineService --> Estimator
    SurveillanceService --> CUSUMEngine

    IngestService --> ORM
    AggService --> ORM
    BaselineService --> ORM
    SurveillanceService --> ORM
    AlertService --> ORM
    AuditService --> ORM

    ORM --> DB
    TaskWorker --> SurveillanceService
    TaskWorker --> IngestService
```

---

## 3. Layer Specifications and Boundaries

### 3.1 API Layer (`app/api/`)
- **Technology:** FastAPI, Pydantic v2.
- **Responsibilities:**
  - Route HTTP requests and deserialize payloads via Pydantic request models.
  - Enforce authentication via JWT and verify Role-Based Access Control (RBAC).
  - Isolate tenant data by injecting the authenticated user's organization/laboratory context into application services.
  - Serialize output responses via Pydantic response models.
  - Translate application exceptions into structured HTTP status codes (400, 401, 403, 404, 422, 500).
- **Prohibitions:** The API layer must never execute SQL queries directly, never compute statistical algorithms, and never modify domain entities outside application services.

### 3.2 Application Layer (`app/services/`)
- **Responsibilities:**
  - Orchestrate domain operations, manage database transaction boundaries (`db.commit()`, `db.rollback()`), and invoke the statistical kernel.
  - **`ASTIngestionService`:** Validates incoming isolate batches, deduplicates records, resolves organism and antibiotic foreign keys, and persists `ast_observations`.
  - **`MonthlyAggregationService`:** Rolls up individual isolate records into discrete monthly observation counts `(lab_id, month, organism_id, antibiotic_id, n_tested, n_resistant)` to feed into the detection engine.
  - **`BaselineAssessmentService`:** Extracts historical calibration periods ($T_{\text{cal}} = 12$ months), constructs the calibration DataFrame, calls `BaselineIntegrityEngine.evaluate_all()`, and records the resulting `BaselineAssessment` entity (`ACCEPTED`, `REVIEW`, `REJECTED`).
  - **`SurveillanceMonitoringService`:** Gathers prospective monthly aggregates, verifies baseline eligibility, calls `CUSUMDetector.detect()`, creates `DetectionRun` records, and raises `SurveillanceAlert` records upon threshold exceedance ($S_t \ge h$).
  - **`AlertManagementService`:** Handles alert acknowledgments, investigations, and clinical review overrides (`REVIEW` $\to$ monitored).
- **Prohibitions:** Application services must not depend on HTTP request objects (FastAPI `Request`) or presentation-layer concepts.

### 3.3 Domain Layer (`app/domain/`)
- **Responsibilities:**
  - Define core business entities (`User`, `Organization`, `Laboratory`, `Organism`, `Antibiotic`, `ASTObservation`, `BaselineAssessment`, `DetectionRun`, `SurveillanceAlert`, `AuditEvent`).
  - Define domain value objects and enumerations (`BaselineStatus`, `AlertStatus`, `TestingStandard`, `DatePrecision`, `ASTMethod`).
  - Declare abstract repository interfaces (ports) implemented by the infrastructure layer.
- **Prohibitions:** Pure Python code with zero external framework dependencies (no FastAPI, no SQLAlchemy).

### 3.4 Detection Engine (`src/`)
- **Location:** Existing `src/` directory.
- **Responsibilities:**
  - Autonomous statistical calculation engine.
  - Ingests clean in-memory DataFrames or dictionaries; returns structured result dataclasses (`BaselineResult`, `PipelineRunResult`).
- **Integration Boundary:**
  - Application services construct input DataFrames matching `src/detector_cusum.py` requirements (`lab_id`, `month`, `n_tested`, `n_resistant`).
  - Application services convert detector results into persistent SQLAlchemy database entities.
  - **Code Isolation Rule:** Application code imports from `src.*`. The code inside `src/` **never** imports from `app.*`. This guarantees zero circular dependencies and preserves existing test coverage.

### 3.5 Infrastructure Layer (`app/infrastructure/`)
- **Technology:** SQLAlchemy 2.0, Alembic, PostgreSQL (psycopg3 or asyncpg).
- **Responsibilities:**
  - Map domain entities to relational PostgreSQL tables via SQLAlchemy declarative models.
  - Implement repository interfaces to execute optimized database queries.
  - Manage database connection pooling, transactions, and session lifecycle.
  - Maintain schema migrations via Alembic.

---

## 4. Packaging and Directory Structure

The proposed full-stack backend directory structure integrates cleanly alongside existing research assets:

```
c:\Users\Administrator\Downloads\AMR Sentinel\
├── app/                                # Application package (NEW)
│   ├── __init__.py
│   ├── main.py                         # FastAPI application factory
│   ├── config.py                       # Pydantic Settings & environment variables
│   ├── api/                            # API Layer
│   │   ├── __init__.py
│   │   ├── dependencies.py             # Auth, DB session, service injection
│   │   └── v1/                         # API Version 1 routers
│   │       ├── __init__.py
│   │       ├── auth.py                 # Login, tokens, user profile
│   │       ├── organizations.py        # Organization management
│   │       ├── laboratories.py         # Laboratory management
│   │       ├── references.py           # Organisms, antibiotics, standards
│   │       ├── ast.py                  # AST observation ingestion & queries
│   │       ├── baselines.py            # Baseline assessment triggers & results
│   │       ├── detection.py            # CUSUM surveillance runs
│   │       ├── alerts.py               # Alert investigation & review override
│   │       └── surveillance.py         # Surveillance dashboard summaries
│   ├── services/                       # Application Layer (Orchestrators)
│   │   ├── __init__.py
│   │   ├── ast_ingestion.py            # AST batch parser & validator
│   │   ├── aggregation_service.py      # Monthly rollups (isolates -> counts)
│   │   ├── baseline_service.py         # Integrates src/baseline_integrity.py
│   │   ├── surveillance_service.py     # Integrates src/detector_cusum.py
│   │   ├── alert_service.py            # Alert lifecycle & override workflow
│   │   └── audit_service.py            # Audit event logging
│   ├── domain/                         # Domain Layer (Pure Python)
│   │   ├── __init__.py
│   │   ├── models.py                   # Domain models & dataclasses
│   │   └── enums.py                    # Domain enumerations
│   ├── schemas/                        # Pydantic Request/Response DTOs
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── laboratory.py
│   │   ├── ast.py
│   │   ├── baseline.py
│   │   ├── alert.py
│   │   └── surveillance.py
│   └── infrastructure/                 # Infrastructure Layer
│       ├── __init__.py
│       ├── database.py                 # SQLAlchemy engine & session factory
│       ├── models/                     # SQLAlchemy ORM table models
│       │   ├── __init__.py
│       │   ├── user.py
│       │   ├── laboratory.py
│       │   ├── reference.py
│       │   ├── ast_observation.py
│       │   ├── baseline.py
│       │   ├── detection.py
│       │   ├── alert.py
│       │   └── audit.py
│       └── repositories/               # Data access repositories
│           ├── __init__.py
│           ├── laboratory_repo.py
│           ├── ast_repo.py
│           ├── baseline_repo.py
│           └── alert_repo.py
├── alembic/                            # Database migrations (NEW)
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── src/                                # Existing Core Statistical Kernel (UNTOUCHED)
├── tests/                              # Existing Test Suite (UNTOUCHED)
├── tests_app/                          # Application & API Integration Tests (NEW)
├── experiments/                        # Frozen Research Scripts (UNTOUCHED)
└── docs/                               # Documentation & Specifications
    └── architecture/                   # Milestone 9.1 deliverables
```

---

## 5. Concurrency, Execution Models, and Background Tasks

Surveillance workflows have distinct execution profiles:
1. **Interactive Queries (Synchronous):** Fetching laboratory profiles, viewing alert histories, or acknowledging an alert must complete in $< 100$ ms. Handled directly by FastAPI request-response workers.
2. **Batch AST File Ingestion (Asynchronous):** Uploading a CSV containing 10,000 isolates requires parsing, date validation, organism matching, and bulk insertion. Handled via FastAPI `BackgroundTasks` (for development/single-node deployments) or an asynchronous task queue (e.g., Celery/Redis in multi-node production deployments), returning a `202 Accepted` response with an ingestion job ID.
3. **Scheduled Surveillance Sweeps (Periodic):** Monthly CUSUM evaluations across all enrolled laboratories execute via an automated cron trigger or background scheduler, recording run metadata and alert logs in the database.

---

## 6. Security and Multi-Tenancy Architecture

- **Organizational Isolation:** Every laboratory belongs to an `Organization`. Access to laboratory records, AST feeds, and alerts is strictly scoped by organization membership.
- **Role-Based Access Control (RBAC):**
  - `GLOBAL_ADMIN`: Platform-wide configuration, reference data updates, system health monitoring.
  - `NETWORK_EPIDEMIOLOGIST`: Regional multi-facility surveillance overview, cross-laboratory reporting, baseline review overrides.
  - `LAB_DIRECTOR`: Full administrative control over specific laboratory data, AST ingestion, baseline evaluation, and alert acknowledgment.
  - `LAB_TECHNICIAN`: Read access and batch AST data upload capability.
- **Audit Logging:** Every baseline classification decision, review override, alert state change, and batch upload triggers an immutable `AuditEvent` recording user identity, timestamp, IP address, and payload diff.
