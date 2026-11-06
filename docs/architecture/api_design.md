# AMR Sentinel — Milestone 9.1
## REST API Architecture and Endpoint Specification

**Document:** `docs/architecture/api_design.md`  
**Milestone:** 9.1 — Software Architecture Audit  
**Date:** November 2026  
**Status:** Completed  
**Technology Framework:** FastAPI, Pydantic v2, OpenAPI 3.1.  
**Base Path:** `/api/v1`  

---

## 1. API Architecture Principles

1. **RESTful Resource Hierarchy:** Predictable URL paths organized around core surveillance entities: organizations, laboratories, reference taxonomies, AST observations, baseline assessments, detection runs, and alerts.
2. **Consistent Response Envelope:** All successful endpoints return a standard JSON payload:
   ```json
   {
     "success": true,
     "data": { ... },
     "meta": { "timestamp": "2026-11-06T12:00:00Z", "version": "1.0.0" }
   }
   ```
3. **Structured Error Format (RFC 7807 inspired):**
   ```json
   {
     "success": false,
     "error": {
       "code": "BASELINE_REJECTED",
       "message": "Historical data failed stability screening due to significant step-change.",
       "details": [ { "test": "changepoint", "p_value": 0.0021 } ]
     }
   }
   ```
4. **Role-Based Access Control (RBAC):** Every endpoint enforces permissions via JWT bearer tokens containing `user_id`, `organization_id`, and `role`. Roles:
   - `GLOBAL_ADMIN`
   - `NETWORK_EPIDEMIOLOGIST`
   - `LAB_DIRECTOR`
   - `LAB_TECHNICIAN`

---

## 2. Endpoint Specifications

### 2.1 System & Health

#### `GET /api/v1/health`
- **Purpose:** Liveness and readiness probe for container orchestrators and load balancers.
- **Request:** None.
- **Response Model:** `HealthResponseSchema`
  ```json
  {
    "status": "healthy",
    "database": "connected",
    "version": "1.0.0"
  }
  ```
- **Auth:** Public.

#### `GET /api/v1/version`
- **Purpose:** Returns platform metadata, statistical engine configuration, and frozen algorithm versions.
- **Response Model:** `VersionInfoSchema`
- **Auth:** Public.

---

### 2.2 Authentication & User Management

#### `POST /api/v1/auth/login`
- **Purpose:** Authenticates user credentials and issues JWT access and refresh tokens.
- **Request Model:** `LoginRequestSchema` (`email`, `password`)
- **Response Model:** `TokenResponseSchema` (`access_token`, `token_type`, `expires_in`, `refresh_token`, `user_profile`)
- **Errors:** 401 Unauthorized (invalid credentials), 403 Forbidden (inactive account).
- **Auth:** Public.

#### `GET /api/v1/users/me`
- **Purpose:** Retrieves authenticated user profile, organization context, and assigned laboratories.
- **Response Model:** `UserProfileSchema`
- **Auth:** Any authenticated user.

---

### 2.3 Organization & Laboratory Management

#### `POST /api/v1/organizations`
- **Purpose:** Registers a new hospital network or surveillance authority.
- **Request Model:** `CreateOrganizationSchema` (`name`, `code`, `country_code`)
- **Response Model:** `OrganizationResponseSchema`
- **Auth:** `GLOBAL_ADMIN`.

#### `POST /api/v1/laboratories`
- **Purpose:** Registers a new diagnostic laboratory within an organization.
- **Request Model:** `CreateLaboratorySchema` (`organization_id`, `lab_code`, `name`, `facility_type`, `country`, `subregion`, `city`)
- **Response Model:** `LaboratoryResponseSchema`
- **Auth:** `GLOBAL_ADMIN`, `LAB_DIRECTOR`.

#### `GET /api/v1/laboratories`
- **Purpose:** Lists laboratories accessible to the authenticated user.
- **Query Params:** `organization_id` (optional), `is_active` (bool), `page` (int), `page_size` (int).
- **Response Model:** `PaginatedLaboratoriesSchema`
- **Auth:** Any authenticated user (scoped to user's assigned facilities).

---

### 2.4 Reference Taxonomy Data

#### `GET /api/v1/references/organisms`
- **Purpose:** Search and retrieve standardized bacterial species and serotype taxonomies.
- **Query Params:** `query` (str), `organism_group` (str), `limit` (int).
- **Response Model:** `List[OrganismSchema]`
- **Auth:** Any authenticated user.

#### `GET /api/v1/references/antibiotics`
- **Purpose:** Search and retrieve standardized antimicrobial agents, codes, and drug classes.
- **Query Params:** `drug_class` (str), `code` (str).
- **Response Model:** `List[AntibioticSchema]`
- **Auth:** Any authenticated user.

---

### 2.5 AST Observation Ingestion & Querying

#### `POST /api/v1/ast/observations/batch`
- **Purpose:** Ingests a batch of raw isolate-level AST observations (via JSON or multipart CSV upload).
- **Request Model:** `BatchASTUploadRequestSchema` or CSV file containing required provenance fields (`isolate_identifier`, `laboratory_id`, `organism_code`, `antibiotic_code`, `collection_date`, `date_precision`, `raw_phenotype`, `mic_value_mg_l`, `disk_zone_diameter_mm`).
- **Response Model:** `BatchIngestionResponseSchema` (`job_id`, `records_processed`, `records_accepted`, `validation_errors`, `warnings`).
- **Status Code:** `200 OK` (for small batches $\le 1000$ rows) or `202 Accepted` (for asynchronous worker background processing).
- **Auth:** `LAB_DIRECTOR`, `LAB_TECHNICIAN`.

#### `GET /api/v1/ast/observations`
- **Purpose:** Queries isolate-level AST records with filtering.
- **Query Params:** `laboratory_id`, `organism_id`, `antibiotic_id`, `start_date`, `end_date`, `raw_phenotype`, `page`, `page_size`.
- **Response Model:** `PaginatedASTObservationsSchema`
- **Auth:** Authenticated users with laboratory read permissions.

#### `GET /api/v1/ast/aggregates`
- **Purpose:** Retrieves pre-aggregated monthly observation counts `(n_tested, n_resistant)` used by the surveillance detector.
- **Query Params:** `laboratory_id`, `organism_id`, `antibiotic_id`, `start_month`, `end_month`.
- **Response Model:** `List[MonthlyAggregateSchema]`
- **Auth:** Authenticated users.

---

### 2.6 Baseline Integrity Assessment

#### `POST /api/v1/baselines/assess`
- **Purpose:** Triggers Phase I baseline integrity screening for a specified laboratory, organism, and antibiotic across a historical 12-month calibration period.
- **Request Model:** `TriggerBaselineAssessmentSchema`
  ```json
  {
    "laboratory_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "organism_id": "7ca85f64-5717-4562-b3fc-2c963f66afa7",
    "antibiotic_id": "9da85f64-5717-4562-b3fc-2c963f66afa8",
    "calibration_start_month": "2023-01",
    "calibration_end_month": "2023-12"
  }
  ```
- **Response Model:** `BaselineAssessmentResponseSchema`
  ```json
  {
    "id": "1fa85f64-5717-4562-b3fc-2c963f66afb0",
    "integrity_status": "ACCEPTED",
    "baseline_probability": 0.052,
    "confidence_interval": { "ci_lower": 0.038, "ci_upper": 0.071 },
    "total_isolates_tested": 412,
    "valid_months": 12,
    "changepoint_detected": false,
    "trend_detected": false,
    "exclusion_reason": null,
    "assessed_at": "2026-11-06T14:30:00Z"
  }
  ```
- **Auth:** `LAB_DIRECTOR`, `NETWORK_EPIDEMIOLOGIST`.

#### `POST /api/v1/baselines/{id}/override`
- **Purpose:** Executes an auditable clinical review override for a baseline classified as `REVIEW`, permitting CUSUM monitoring under Strategy D rules.
- **Request Model:** `BaselineOverrideRequestSchema` (`justification_text`, `supporting_evidence`)
- **Response Model:** `BaselineAssessmentResponseSchema`
- **Errors:** 400 Bad Request if baseline is `REJECTED` (hard structural failures cannot be overridden).
- **Auth:** `NETWORK_EPIDEMIOLOGIST`, `GLOBAL_ADMIN`.

---

### 2.7 Surveillance Detection Runs & Alerting

#### `POST /api/v1/detection/execute`
- **Purpose:** Executes a Phase II sequential CUSUM surveillance run on prospective monthly data for qualified facilities.
- **Request Model:** `ExecuteDetectionRunSchema`
  ```json
  {
    "laboratory_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "organism_id": "7ca85f64-5717-4562-b3fc-2c963f66afa7",
    "antibiotic_id": "9da85f64-5717-4562-b3fc-2c963f66afa8",
    "baseline_assessment_id": "1fa85f64-5717-4562-b3fc-2c963f66afb0",
    "monitoring_start_month": "2024-01",
    "monitoring_end_month": "2024-12"
  }
  ```
- **Response Model:** `DetectionRunResponseSchema` (`id`, `status`, `scored_months`, `alerts_raised`, `runtime_seconds`)
- **Auth:** `LAB_DIRECTOR`, `NETWORK_EPIDEMIOLOGIST`.

#### `GET /api/v1/alerts`
- **Purpose:** Lists surveillance alerts filtered by facility, organism, antibiotic, status, or date range.
- **Query Params:** `laboratory_id`, `alert_status` (`NEW`, `ACKNOWLEDGED`, `UNDER_INVESTIGATION`), `start_month`, `end_month`, `page`, `page_size`.
- **Response Model:** `PaginatedAlertsSchema`
- **Auth:** Any authenticated user (scoped to permissions).

#### `PATCH /api/v1/alerts/{id}/status`
- **Purpose:** Updates an alert's lifecycle status (acknowledgment, investigation outcome).
- **Request Model:** `UpdateAlertStatusSchema` (`status`, `investigation_notes`)
- **Response Model:** `SurveillanceAlertSchema`
- **Auth:** `LAB_DIRECTOR`, `NETWORK_EPIDEMIOLOGIST`.

---

### 2.8 Surveillance Dashboards & Network Coverage

#### `GET /api/v1/surveillance/summary`
- **Purpose:** Retrieves executive surveillance metrics for a facility or network over a designated time window.
- **Query Params:** `organization_id`, `start_month`, `end_month`.
- **Response Model:** `SurveillanceSummarySchema`
  - Total facilities monitored.
  - Active baseline qualifications (`ACCEPTED`, `REVIEW`, `REJECTED`).
  - Active alerts count by urgency.
  - Mean detection latency.

#### `GET /api/v1/surveillance/network-coverage`
- **Purpose:** Computes the formal monitoring coverage fraction ($C$) and coverage-stratified sensitivity estimates across an organization's facility network.
- **Response Model:** `NetworkCoverageSchema` (`total_facilities`, `qualified_facilities`, `monitoring_coverage_pct`, `unmonitored_reasons`).
- **Auth:** `NETWORK_EPIDEMIOLOGIST`, `GLOBAL_ADMIN`.
