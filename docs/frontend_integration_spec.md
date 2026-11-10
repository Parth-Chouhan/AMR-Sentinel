# AMR Sentinel — Frontend Integration Specification
**Milestone 10.0: Next.js Architecture, API Contract & Integration Blueprint**

> **Document Version**: 1.0.0  
> **Backend Baseline**: Commit `4b55029` (Milestone 9.5 Phase E)  
> **Alembic Head**: `c2c1c2494d83`  
> **Target Frontend Stack**: Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, Recharts, TanStack Query, React Hook Form, Zod  
> **Scope Notice**: AMR Sentinel is an academic research and sequential statistical surveillance platform processing synthetic data. It is not intended for clinical diagnostic or prescribing decisions.

---

## 1. Executive Summary & Readiness Assessment

The AMR Sentinel FastAPI backend has completed Milestone 9.5 (PostgreSQL integration, end-to-end prospective surveillance pipeline, concurrency/idempotency protection, and security hardening with 400 passing automated tests). The platform is **ready for frontend implementation**.

All core surveillance operations—authentication, facility discovery, AST file/batch ingestion, row-level validation feedback, monthly aggregation, Phase I baseline integrity evaluation, review overrides, Phase II prospective CUSUM change detection, and alert lifecycle management—are fully operational and validated against live PostgreSQL 18 with row-level locking and multi-tenant isolation.

---

## 2. Complete API Endpoint Inventory

The backend exposes 28 RESTful endpoints under `/api/v1/` and 1 system metadata root:

| # | Method | Path | Tag | Auth / Role Requirement | Summary |
|:---:|:---|:---|:---|:---|:---|
| **1** | `GET` | `/` | System | Public | Root metadata & service status |
| **2** | `GET` | `/api/v1/health` | Health | Public | Database connectivity & health probe |
| **3** | `POST` | `/api/v1/auth/login` | Authentication | Public | Authenticate user & issue JWT |
| **4** | `GET` | `/api/v1/users/me` | Users | Any authenticated user | Current user profile & laboratory memberships |
| **5** | `GET` | `/api/v1/laboratories` | Laboratories | Any authenticated user | List laboratories in user's organization |
| **6** | `POST` | `/api/v1/laboratories` | Laboratories | `GLOBAL_ADMIN`, `NETWORK_EPIDEMIOLOGIST`, `LAB_DIRECTOR` | Register diagnostic laboratory |
| **7** | `GET` | `/api/v1/laboratories/{laboratory_id}` | Laboratories | Assigned member or Org admin | Get laboratory details |
| **8** | `PATCH` | `/api/v1/laboratories/{laboratory_id}` | Laboratories | Lab `ADMIN` or Org admin | Update laboratory metadata |
| **9** | `GET` | `/api/v1/references/organisms` | References | Any authenticated user | Bacterial taxonomy dictionary |
| **10** | `GET` | `/api/v1/references/antibiotics` | References | Any authenticated user | Antimicrobial agent dictionary |
| **11** | `GET` | `/api/v1/references/testing-methods` | References | Any authenticated user | AST platform & instrument reference |
| **12** | `GET` | `/api/v1/references/testing-standards` | References | Any authenticated user | Breakpoint standards (CLSI, EUCAST) |
| **13** | `POST` | `/api/v1/ast/observations/batch` | AST Ingestion | Lab member (`INGEST_DATA`/`ADMIN`) | Ingest JSON AST observations batch |
| **14** | `POST` | `/api/v1/ast/observations/upload` | AST Ingestion | Lab member (`INGEST_DATA`/`ADMIN`) | Upload CSV/JSON AST file with validation |
| **15** | `GET` | `/api/v1/ast/observations` | AST Ingestion | Lab member or Org admin | Query paginated AST observations |
| **16** | `GET` | `/api/v1/ast/observations/{observation_id}` | AST Ingestion | Lab member or Org admin | Inspect single AST observation detail |
| **17** | `GET` | `/api/v1/ast/ingestion-jobs/{job_id}` | AST Ingestion | Lab member or Org admin | Ingestion job status & row validation report |
| **18** | `POST` | `/api/v1/ast/aggregates/compute` | AST Ingestion | Lab member or Org admin | Compute monthly surveillance rollups |
| **19** | `GET` | `/api/v1/ast/aggregates` | AST Ingestion | Lab member or Org admin | Query monthly resistance aggregates |
| **20** | `POST` | `/api/v1/baselines/assess` | Baseline Assessments | Lab member or Org admin | Run Phase I baseline integrity screening |
| **21** | `GET` | `/api/v1/baselines` | Baseline Assessments | Lab member or Org admin | List historical baseline assessments |
| **22** | `GET` | `/api/v1/baselines/{assessment_id}` | Baseline Assessments | Lab member or Org admin | Baseline assessment detail & CI metrics |
| **23** | `POST` | `/api/v1/baselines/{assessment_id}/override` | Baseline Assessments | `GLOBAL_ADMIN`, `NETWORK_EPIDEMIOLOGIST`, `LAB_DIRECTOR` | Approve review override for `REVIEW` baseline |
| **24** | `POST` | `/api/v1/detection/execute` | CUSUM Surveillance | Lab member or Org admin | Execute prospective CUSUM surveillance run |
| **25** | `GET` | `/api/v1/detection/runs` | CUSUM Surveillance | Lab member or Org admin | List surveillance detection runs |
| **26** | `GET` | `/api/v1/detection/runs/{run_id}` | CUSUM Surveillance | Lab member or Org admin | Detection run detail, metrics & alerts |
| **27** | `GET` | `/api/v1/alerts` | Surveillance Alerts | Lab member or Org admin | List actionable early-warning alerts |
| **28** | `GET` | `/api/v1/alerts/{alert_id}` | Surveillance Alerts | Lab member or Org admin | Single alert detail & evidence |
| **29** | `PATCH` | `/api/v1/alerts/{alert_id}/status` | Surveillance Alerts | Lab member or Org admin | Update alert lifecycle status |

---

## 3. Authentication & Session Architecture

### 3.1 Authentication Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant NextApp as Next.js Client
    participant AuthContext as Auth State / TanStack Query
    participant API as FastAPI Backend (/api/v1)

    User->>NextApp: Enter Email & Password
    NextApp->>API: POST /api/v1/auth/login {email, password}
    alt Valid Credentials
        API-->>NextApp: 200 OK {access_token, token_type: "bearer", expires_in: 3600, user}
        NextApp->>AuthContext: Store access_token (Secure HTTP-Only Cookie or In-Memory + Refresh)
        NextApp->>API: GET /api/v1/users/me (Header: Bearer token)
        API-->>NextApp: 200 OK UserWithMembershipsResponse
        NextApp->>User: Redirect to /dashboard
    else Invalid Credentials
        API-->>NextApp: 401 Unauthorized {"detail": "Invalid email or password."}
        NextApp->>User: Display error message
    end
```

### 3.2 Token Specifications

- **Token Type**: Bearer JWT (HMAC-SHA256, `HS256`).
- **Standard Lifetime**: 60 minutes (`expires_in: 3600`).
- **Enforced Claims**:
  - `sub`: User UUID string.
  - `exp`: Expiration timestamp (mandatory; missing `exp` tokens are strictly rejected).
  - `iat`: Issuance timestamp.
  - `org_id`: User's primary organization UUID.
  - `role`: System authorization role string.
- **Request Header Format**:  
  `Authorization: Bearer <access_token>`

### 3.3 Authorization Roles & Laboratory Permissions

The platform implements a two-tier authorization model:

1. **System Roles** (`UserRole`):
   - `GLOBAL_ADMIN`: Complete multi-tenant oversight. Can access any laboratory, create organizations, approve baseline overrides.
   - `NETWORK_EPIDEMIOLOGIST`: Cross-facility surveillance oversight within organization. Can create laboratories and approve baseline review overrides.
   - `LAB_DIRECTOR`: Leadership for assigned laboratories. Can create laboratories, approve review overrides, and manage alert dispositions.
   - `LAB_TECHNICIAN`: Facility-level technical staff. Restricted to assigned laboratories. Prohibited from approving baseline overrides.

2. **Laboratory Membership Permissions** (`LaboratoryPermission`):
   - `READ_ONLY`: Can inspect observations, aggregates, baselines, and alerts. Cannot ingest data or update alert states.
   - `INGEST_DATA`: Authorized to upload AST CSV/JSON files and submit batch observations.
   - `MANAGE_ALERTS`: Authorized to update alert lifecycle states (acknowledge, investigate, resolve, dismiss).
   - `ADMIN`: Full administrative control over laboratory metadata and members.

### 3.4 Multi-Tenant Boundary Enforcement

- Cross-organization queries return **`404 Not Found`** rather than `403 Forbidden` to prevent organizational resource enumeration (tenant concealment policy).
- All requests referencing a `laboratory_id` are checked against the authenticated user's organization boundary.
- For `LAB_TECHNICIAN`, the user must hold an explicit `LaboratoryMembership` for that specific laboratory.

---

## 4. TypeScript Request & Response Contracts

### 4.1 Common & Authentication Types

```typescript
export type UUID = string;

export enum UserRole {
  GLOBAL_ADMIN = "GLOBAL_ADMIN",
  NETWORK_EPIDEMIOLOGIST = "NETWORK_EPIDEMIOLOGIST",
  LAB_DIRECTOR = "LAB_DIRECTOR",
  LAB_TECHNICIAN = "LAB_TECHNICIAN",
}

export enum LaboratoryPermission {
  READ_ONLY = "READ_ONLY",
  INGEST_DATA = "INGEST_DATA",
  MANAGE_ALERTS = "MANAGE_ALERTS",
  ADMIN = "ADMIN",
}

export interface User {
  id: UUID;
  organization_id: UUID;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LaboratoryMembership {
  id: UUID;
  user_id: UUID;
  laboratory_id: UUID;
  permission_level: LaboratoryPermission;
  created_at: string;
}

export interface UserWithMemberships extends User {
  memberships: LaboratoryMembership[];
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  user: User;
}
```

### 4.2 Laboratory & Reference Dictionaries

```typescript
export enum FacilityType {
  HOSPITAL_CLINICAL = "HOSPITAL_CLINICAL",
  REFERENCE_LAB = "REFERENCE_LAB",
  PUBLIC_HEALTH = "PUBLIC_HEALTH",
  COMMERCIAL_DIAGNOSTIC = "COMMERCIAL_DIAGNOSTIC",
  RESEARCH_INSTITUTE = "RESEARCH_INSTITUTE",
}

export interface Laboratory {
  id: UUID;
  organization_id: UUID;
  lab_code: string;
  name: string;
  facility_type: FacilityType;
  country: string;
  subregion: string | null;
  city: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LaboratoryCreate {
  lab_code: string;
  name: string;
  facility_type?: FacilityType;
  country: string;
  subregion?: string;
  city?: string;
  is_active?: boolean;
  organization_id?: UUID;
}

export interface LaboratoryUpdate {
  name?: string;
  facility_type?: FacilityType;
  country?: string;
  subregion?: string;
  city?: string;
  is_active?: boolean;
}

export interface Organism {
  id: UUID;
  tax_id: number;
  organism_group: string;
  scientific_name: string;
  genus: string;
  species: string;
  created_at: string;
}

export interface Antibiotic {
  id: UUID;
  name: string;
  code: string;
  drug_class: string;
  atc_code: string | null;
  created_at: string;
}
```

### 4.3 AST Data Ingestion & Observation Types

```typescript
export enum RawPhenotype {
  SUSCEPTIBLE = "SUSCEPTIBLE",
  INTERMEDIATE = "INTERMEDIATE",
  RESISTANT = "RESISTANT",
  NOT_DEFINED = "NOT_DEFINED",
}

export interface ASTObservationInput {
  laboratory_code?: string;
  laboratory_id?: UUID;
  isolate_id?: string;
  organism: string;
  antibiotic: string;
  collection_date: string; // YYYY-MM-DD, YYYY-MM, or YYYY
  collection_date_precision?: "DAY" | "YEAR_MONTH" | "YEAR";
  test_date?: string;
  measurement_sign?: "<=" | "==" | ">=" | "<" | ">";
  mic_value_mg_l?: number;
  disk_zone_diameter_mm?: number;
  raw_phenotype: RawPhenotype;
  testing_method?: string;
  testing_standard?: string;
  standard_version?: string;
  vendor?: string;
  source_record_id?: string;
  source_dataset?: string;
}

export interface ASTBatchUploadRequest {
  laboratory_id?: UUID;
  observations: ASTObservationInput[];
}

export interface RowValidationFeedback {
  row_index: number;
  status: "ACCEPTED" | "REJECTED";
  isolate_id: string | null;
  source_record_id: string | null;
  field: string | null;
  rejection_reason: string | null;
}

export interface ASTIngestionJob {
  id: UUID;
  laboratory_id: UUID;
  status: "PENDING" | "PROCESSING" | "COMPLETED" | "FAILED";
  source_filename: string;
  source_format: "CSV" | "JSON";
  total_rows: number;
  accepted_rows: number;
  rejected_rows: number;
  validation_errors: RowValidationFeedback[] | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ASTObservation {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  testing_method_id: UUID | null;
  testing_standard_id: UUID | null;
  ingestion_job_id: UUID | null;
  isolate_identifier: string | null;
  specimen_type: string | null;
  collection_date: string;
  collection_date_precision: "DAY" | "YEAR_MONTH" | "YEAR";
  ast_test_date: string | null;
  measurement_sign: string | null;
  mic_value_mg_l: number | null;
  disk_zone_diameter_mm: number | null;
  raw_phenotype: RawPhenotype;
  is_interpretable: boolean;
  is_resistant: boolean;
  is_epidemiological_duplicate: boolean;
  vendor: string | null;
  standard_version: string | null;
  source_dataset: string;
  source_record_id: string | null;
  created_at: string;
  organism?: Organism;
  antibiotic?: Antibiotic;
}
```

### 4.4 Monthly Aggregates Types

```typescript
export interface MonthlyASTAggregate {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  year_month: string; // YYYY-MM
  month_index: number;
  n_tested: number;
  n_resistant: number;
  n_intermediate: number;
  n_susceptible: number;
  n_not_defined: number;
  n_excluded: number;
  raw_resistance_proportion: number;
  is_sparse_month: boolean;
  is_missing_month: boolean;
  created_at: string;
}

export interface MonthlyAggregationRequest {
  laboratory_id: UUID;
  organism_id?: UUID;
  antibiotic_id?: UUID;
  start_year_month?: string; // YYYY-MM
  end_year_month?: string;   // YYYY-MM
}
```

### 4.5 Baseline Integrity & CUSUM Detection Types

```typescript
export enum BaselineEligibilityStatus {
  ACCEPTED = "ACCEPTED",
  REVIEW = "REVIEW",
  REJECTED = "REJECTED",
}

export interface BaselineAssessmentRequest {
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  calibration_start_month?: string; // YYYY-MM
  force_reassess?: boolean;
}

export interface BaselineOverrideRequest {
  justification: string; // min 10, max 2000 chars
  is_research_override?: boolean;
}

export interface BaselineAssessment {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  calibration_start_month: string;
  calibration_end_month: string;
  calibration_months_count: number;
  valid_observations_count: number;
  missing_observations_count: number;
  total_tested: number;
  total_resistant: number;
  baseline_probability: number | null;
  ci_lower_95: number | null;
  ci_upper_95: number | null;
  integrity_status: BaselineEligibilityStatus;
  assessment_reasons: string[] | null;
  explanation: string | null;
  trend_detected: boolean;
  trend_p_value: number | null;
  changepoint_detected: boolean;
  changepoint_p_value: number | null;
  is_override_approved: boolean;
  override_approved_by_user_id: UUID | null;
  override_justification: string | null;
  override_timestamp: string | null;
  is_research_override: boolean;
  algorithm_version: string;
  created_at: string;
  laboratory?: Laboratory;
  organism?: Organism;
  antibiotic?: Antibiotic;
}

export interface DetectionRunRequest {
  baseline_assessment_id: UUID;
  monitoring_start_month?: string; // YYYY-MM
  monitoring_end_month?: string;   // YYYY-MM
  delta?: number;                  // default 0.10, > 0.0, < 1.0
  h?: number;                      // default 8.0, > 0.0
}

export interface DetectionRun {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  baseline_assessment_id: UUID;
  monitoring_start_month: string;
  monitoring_end_month: string;
  detector_name: string;
  delta_parameter: number;
  h_threshold_parameter: number;
  scored_months_count: number;
  total_alerts_count: number;
  run_status: "COMPLETED" | "FAILED";
  executed_at: string;
  laboratory?: Laboratory;
  organism?: Organism;
  antibiotic?: Antibiotic;
}
```

### 4.6 Surveillance Alerts & Operational Lifecycle Types

```typescript
export enum AlertStatus {
  NEW = "NEW",
  ACKNOWLEDGED = "ACKNOWLEDGED",
  UNDER_INVESTIGATION = "UNDER_INVESTIGATION",
  RESOLVED = "RESOLVED",
  DISMISSED = "DISMISSED",
}

export interface SurveillanceAlert {
  id: UUID;
  detection_run_id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  alert_month: string; // YYYY-MM
  month_index: number;
  cusum_score: number;
  decision_threshold: number; // h = 8.0
  observed_n_tested: number;
  observed_n_resistant: number;
  observed_proportion: number;
  baseline_probability: number;
  delta_parameter: number;
  alert_status: AlertStatus;
  investigation_notes: string | null;
  dismissal_reason: string | null;
  acknowledged_by_user_id: UUID | null;
  acknowledged_at: string | null;
  resolved_by_user_id: UUID | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
  laboratory?: Laboratory;
  organism?: Organism;
  antibiotic?: Antibiotic;
}

export interface AlertStatusUpdateRequest {
  status: AlertStatus;
  investigation_notes?: string; // max 2000 chars
  dismissal_reason?: string;    // mandatory if status === DISMISSED, max 1000 chars
}
```

---

## 5. API Error Handling & Status Conventions

### 5.1 Standard Error Payload Format

FastAPI produces standardized JSON error envelopes:

```json
{
  "detail": "Descriptive human-readable error explanation."
}
```

For schema validation failures (`422 Unprocessable Entity`), FastAPI returns granular field-level issues:

```json
{
  "detail": [
    {
      "loc": ["body", "observations", 0, "organism"],
      "msg": "Field required",
      "type": "missing"
    }
  ]
}
```

### 5.2 Status Code Mapping

| Status Code | Meaning in AMR Sentinel | Frontend Handling Strategy |
|:---|:---|:---|
| **200 OK** | Resource retrieved or updated successfully | Render data, invalidate related queries |
| **201 Created** | Entity created (job, run, lab, baseline) | Toast notification, navigate or refresh view |
| **400 Bad Request** | Business rule violation (e.g. invalid status transition, `REJECTED` baseline execution, missing dismissal reason) | Display contextual alert banner or form field error |
| **401 Unauthorized** | Token missing, invalid, expired, or wrong key | Clear auth state, redirect to `/login?redirect=...` |
| **403 Forbidden** | Role or membership check failed (e.g. technician approving override, unassigned lab access) | Display access denied dialog or disable action button |
| **404 Not Found** | Resource missing or belonging to another organization (multi-tenant concealment) | Render empty state or 404 page |
| **409 Conflict** | Unique constraint violated (e.g. duplicate lab code) | Highlight field with conflict warning |
| **422 Unprocessable** | Request schema or parameter validation failure | Map error paths to React Hook Form field errors |
| **500 Server Error** | Unexpected server failure | Global error boundary toast with retry option |

---

## 6. Frontend Feature-to-Endpoint Mapping

```mermaid
graph TD
    subgraph UI Modules
        M1[Authentication Module]
        M2[Overview Dashboard]
        M3[AST Data Management]
        M4[Ingestion Job Monitor]
        M5[Baseline Integrity Manager]
        M6[CUSUM Detection Monitor]
        M7[Detection Run History]
        M8[Alert Lifecycle Center]
        M9[Facility & Lab Settings]
    end

    subgraph Backend API Endpoints
        E1["POST /auth/login<br/>GET /users/me"]
        E2["GET /alerts<br/>GET /baselines<br/>GET /detection/runs<br/>GET /health"]
        E3["GET /ast/observations<br/>GET /ast/observations/{id}<br/>POST /ast/observations/batch"]
        E4["POST /ast/observations/upload<br/>GET /ast/ingestion-jobs/{id}"]
        E5["GET /baselines<br/>POST /baselines/assess<br/>POST /baselines/{id}/override"]
        E6["POST /ast/aggregates/compute<br/>GET /ast/aggregates<br/>POST /detection/execute"]
        E7["GET /detection/runs<br/>GET /detection/runs/{id}"]
        E8["GET /alerts<br/>GET /alerts/{id}<br/>PATCH /alerts/{id}/status"]
        E9["GET /laboratories<br/>POST /laboratories<br/>PATCH /laboratories/{id}"]
    end

    M1 --> E1
    M2 --> E2
    M3 --> E3
    M4 --> E4
    M5 --> E5
    M6 --> E6
    M7 --> E7
    M8 --> E8
    M9 --> E9
```

### Module 1: Authentication & Session
- **Path**: `/login`, `/profile`
- **Endpoints**: `POST /api/v1/auth/login`, `GET /api/v1/users/me`
- **Capabilities**: Form login with Zod validation, token persistence, user role/membership decoding, automatic redirect based on access level.

### Module 2: Overview Dashboard
- **Path**: `/dashboard`
- **Endpoints**: `GET /api/v1/health`, `GET /api/v1/alerts?laboratory_id=...&alert_status=NEW`, `GET /api/v1/baselines?laboratory_id=...`, `GET /api/v1/detection/runs?laboratory_id=...&limit=5`
- **Capabilities**: System connectivity status, active alarm counter, baseline qualification ratio (`ACCEPTED` vs `REVIEW` vs `REJECTED`), recent detection runs, laboratory switcher selector.

### Module 3: AST Data Management
- **Path**: `/ast/observations`
- **Endpoints**: `GET /api/v1/ast/observations`, `GET /api/v1/ast/observations/{id}`, `POST /api/v1/ast/observations/batch`, `GET /api/v1/references/organisms`, `GET /api/v1/references/antibiotics`
- **Capabilities**: Server-paginated observation table, bug-drug filtering, raw phenotype filter (`RESISTANT`, `INTERMEDIATE`, `SUSCEPTIBLE`), slide-over drawer showing single observation provenance (separating MIC values from disk zone diameters), manual single/batch observation entry.

### Module 4: Ingestion Job Monitoring
- **Path**: `/ast/ingestion`
- **Endpoints**: `POST /api/v1/ast/observations/upload`, `GET /api/v1/ast/ingestion-jobs/{id}`
- **Capabilities**: Drag-and-drop CSV and JSON upload zone with client-side preview, optional `Idempotency-Key` submission, real-time polling of ingestion job progress, validation report breakdown (total rows, accepted rows, rejected rows, expandable error accordion highlighting row number, invalid field, and rejection reason).

### Module 5: Baseline Integrity Management
- **Path**: `/surveillance/baselines`
- **Endpoints**: `GET /api/v1/baselines`, `POST /api/v1/baselines/assess`, `POST /api/v1/baselines/{id}/override`
- **Capabilities**: Baseline evaluation table with status pills (`ACCEPTED` green, `REVIEW` amber, `REJECTED` red), trigger Phase I assessment dialog (selecting target organism, antibiotic, optional start month, and `force_reassess` checkbox), detailed baseline modal displaying:
  - Estimated baseline probability $p_0$
  - 95% Wilson Score Confidence Interval $[p_{\text{lower}}, p_{\text{upper}}]$ rendered via Recharts
  - Trend test $p$-value and changepoint $p$-value (Bonferroni-corrected)
  - Epidemiologist Review Override action (accessible only to `GLOBAL_ADMIN`, `NETWORK_EPIDEMIOLOGIST`, `LAB_DIRECTOR`) requiring mandatory justification text (min 10 chars).

### Module 6: Prospective CUSUM Monitoring & Aggregation
- **Path**: `/surveillance/cusum`
- **Endpoints**: `POST /api/v1/ast/aggregates/compute`, `GET /api/v1/ast/aggregates`, `POST /api/v1/detection/execute`
- **Capabilities**: Trigger monthly rollup computation for a laboratory, review time-series aggregate counts ($n_{\text{tested}}$, $n_{\text{resistant}}$), execute prospective binomial CUSUM sequential detection run against an approved baseline ($\delta = 0.10, h = 8.0$), interactive time-series chart showing resistance proportion trajectory alongside alarm threshold.

### Module 7: Detection Run History
- **Path**: `/surveillance/runs`
- **Endpoints**: `GET /api/v1/detection/runs`, `GET /api/v1/detection/runs/{run_id}`
- **Capabilities**: Audit history of all CUSUM surveillance runs for the laboratory, scored months count, alarm count badge, inspection view showing execution key, parameter configuration ($\delta, h$), and associated alerts.

### Module 8: Surveillance Alert Management Center
- **Path**: `/surveillance/alerts`
- **Endpoints**: `GET /api/v1/alerts`, `GET /api/v1/alerts/{alert_id}`, `PATCH /api/v1/alerts/{alert_id}/status`
- **Capabilities**: Actionable early-warning alarm table filterable by status (`NEW`, `ACKNOWLEDGED`, `UNDER_INVESTIGATION`, `RESOLVED`, `DISMISSED`) and bug-drug pair. Full state machine transition controls:
  - *Acknowledge*: Changes status to `ACKNOWLEDGED`, captures timestamp and user.
  - *Investigate*: Transitions to `UNDER_INVESTIGATION`, provides investigation notes field.
  - *Resolve*: Marks cluster resolved, captures resolution audit metadata.
  - *Dismiss*: Opens dismissal dialog requiring non-empty rationale (e.g. transient testing artifact).
  - Row-level lock indicator and transition validation banner.

### Module 9: Laboratory & Organization Administration
- **Path**: `/settings/laboratories`
- **Endpoints**: `GET /api/v1/laboratories`, `POST /api/v1/laboratories`, `GET /api/v1/laboratories/{id}`, `PATCH /api/v1/laboratories/{id}`
- **Capabilities**: Facility directory, register new laboratory dialog (for authorized administrative roles), edit facility details (facility type, region, active status).

---

## 7. Missing Backend Capabilities & Recommendations

While the core surveillance workflow is fully functional, adding the following backend endpoints would optimize frontend performance and user experience:

| Feature / Gap | Current Workaround | Recommended New Backend Endpoint | Priority |
|:---|:---|:---|:---:|
| **Dashboard KPI Summary** | Frontend calls 4 endpoints (`/alerts`, `/baselines`, `/detection/runs`, `/ast/aggregates`) and calculates counts client-side | `GET /api/v1/analytics/dashboard-summary?laboratory_id=...` returning total observations, active baselines, open alerts, latest run status in a single round-trip | **Medium** |
| **Integrated Charting Feed** | Frontend manually joins monthly aggregates with detection run scores and baseline metrics | `GET /api/v1/detection/runs/{id}/stream` returning an array of months with `{month, n_tested, n_resistant, proportion, p0, cusum_score, threshold, is_alert}` for 1-click Recharts binding | **High** |
| **Laboratory User Assignment** | Database supports `LaboratoryMembership`, but membership CRUD is not exposed via REST | `GET/POST/DELETE /api/v1/laboratories/{id}/memberships` to allow lab directors to assign technicians and permission levels from the UI | **Medium** |
| **User Password Change** | Passwords must be reset directly or seeded | `POST /api/v1/users/me/change-password` | **Low** |
| **Organization Profile** | User payload has `organization_id`, but organization metadata is not directly inspectable | `GET /api/v1/organizations/{id}` | **Low** |

---

## 8. Recommended Frontend Architecture & Folder Structure

```
frontend/
├── app/                                    # Next.js App Router root
│   ├── (auth)/                             # Authentication route group (unauthenticated layout)
│   │   └── login/
│   │       └── page.tsx                    # Login view (React Hook Form + Zod)
│   ├── (dashboard)/                        # Protected authenticated route group (layout with nav/header)
│   │   ├── layout.tsx                      # Dashboard shell (Sidebar, Facility Selector, User Menu)
│   │   ├── page.tsx                        # Overview Dashboard (KPI cards, alert summary)
│   │   ├── ast/
│   │   │   ├── observations/
│   │   │   │   └── page.tsx                # AST Data Management & Observation Table
│   │   │   └── ingestion/
│   │   │       └── page.tsx                # File Upload & Job Feedback Center
│   │   ├── surveillance/
│   │   │   ├── baselines/
│   │   │   │   └── page.tsx                # Baseline Integrity Management & Overrides
│   │   │   ├── cusum/
│   │   │   │   └── page.tsx                # CUSUM Monitoring & Interactive Charting
│   │   │   ├── runs/
│   │   │   │   └── page.tsx                # Detection Run Audit History
│   │   │   └── alerts/
│   │   │       └── page.tsx                # Alert Management Center (State Machine Actions)
│   │   └── settings/
│   │       └── laboratories/
│   │           └── page.tsx                # Laboratory & Facility Management
│   ├── api/                                # Optional Next.js internal route handlers (for cookie bridging)
│   │   └── auth/
│   │       └── session/route.ts
│   ├── globals.css                         # Tailwind CSS styling directives
│   └── layout.tsx                          # Root layout with QueryClientProvider & ThemeProvider
├── components/
│   ├── ui/                                 # shadcn/ui components (Button, Dialog, Table, Badge, Form, etc.)
│   ├── layout/                             # Shell components: Sidebar, Header, FacilitySwitcher, Breadcrumb
│   ├── charts/                             # Recharts wrappers:
│   │   ├── CusumTrajectoryChart.tsx        # CUSUM S_t score vs decision threshold h
│   │   ├── WilsonConfidenceChart.tsx       # Baseline p0 with Wilson 95% error bars
│   │   └── ResistanceProportionChart.tsx   # Longitudinal monthly resistance proportion stream
│   ├── ast/                                # AST observation drawer, CSV upload dropzone, job error accordion
│   ├── baselines/                          # Assessment dialog, Review Override approval modal
│   └── alerts/                             # Alert detail drawer, Dismissal reason modal, Status transition pill
├── lib/
│   ├── api/                                # Typed API client layer
│   │   ├── client.ts                       # Axios / Fetch client with Bearer interceptor & 401 redirect
│   │   ├── auth.ts                         # Auth endpoints
│   │   ├── ast.ts                          # AST & Ingestion endpoints
│   │   ├── baselines.ts                    # Baseline assessment endpoints
│   │   ├── detection.ts                    # CUSUM detection endpoints
│   │   ├── alerts.ts                       # Surveillance alert endpoints
│   │   ├── laboratories.ts                 # Laboratory endpoints
│   │   └── references.ts                   # Taxonomy & dictionary endpoints
│   ├── hooks/                              # TanStack Query custom hooks:
│   │   ├── useAuth.ts                      # Current user, login, logout, permissions
│   │   ├── useActiveLaboratory.ts          # Selected facility context & local storage persistence
│   │   ├── useAstObservations.ts           # Paginated observation querying
│   │   ├── useIngestionJob.ts              # Real-time job polling
│   │   ├── useBaselines.ts                 # Baseline querying & assessment mutations
│   │   ├── useDetectionRuns.ts             # Detection run execution
│   │   └── useAlerts.ts                    # Alert list & status transition mutations
│   ├── validations/                        # Zod schemas matching backend Pydantic models:
│   │   ├── auth.ts
│   │   ├── ast.ts
│   │   ├── baselines.ts
│   │   ├── detection.ts
│   │   └── alerts.ts
│   └── utils.ts                            # Tailwind cn helper, date formatters, number formatters
├── types/                                  # Shared TypeScript definitions (from Section 4)
│   └── api.ts
├── tailwind.config.js                      # Tailwind styling configuration
├── components.json                         # shadcn/ui configuration
└── tsconfig.json                           # TypeScript configuration
```

---

## 9. Suggested Phased Implementation Sequence

```mermaid
flowchart TD
    P1["Phase 1: Project Setup & Auth Foundation<br/>- Next.js App Router, Tailwind, shadcn/ui<br/>- API client with Bearer interceptors<br/>- Login page, session management, route protection"]
    P2["Phase 2: Shell Layout & Facility Context<br/>- Navigation sidebar, header, user menu<br/>- Global Facility Switcher context<br/>- Laboratory listing & registration dialog"]
    P3["Phase 3: Dictionaries & AST Data Management<br/>- Taxonomy/Drug reference dropdowns<br/>- Server-paginated AST observation table<br/>- Slide-over observation provenance drawer"]
    P4["Phase 4: AST File Upload & Validation Feedback<br/>- Drag-and-drop CSV/JSON upload zone<br/>- Ingestion job status polling<br/>- Row-level validation feedback accordion"]
    P5["Phase 5: Baseline Integrity & Review Overrides<br/>- Baseline evaluation table with status pills<br/>- Phase I assessment modal (with force_reassess)<br/>- Wilson score 95% CI chart & override approval modal"]
    P6["Phase 6: Prospective CUSUM & Interactive Charting<br/>- Monthly aggregation trigger & summary<br/>- Sequential CUSUM monitoring run execution<br/>- Dual-axis Recharts trajectory (S_t vs h=8.0)"]
    P7["Phase 7: Alert Management & Operational Lifecycle<br/>- Early-warning alert table with severity filters<br/>- Row-level locking & transition actions<br/>- Mandatory dismissal reason dialog"]
    P8["Phase 8: Overview Dashboard & Analytics Polish<br/>- Facility overview KPI cards<br/>- Alarm summary feed & status breakdown<br/>- End-to-end integration verification"]

    P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7 --> P8
```

---

## 10. Summary Readiness Verdict

| Category | Readiness Rating | Commentary |
|:---|:---:|:---|
| **API Endpoints Completeness** | **95%** | Complete end-to-end surveillance pipeline available; minor dashboard aggregation endpoints optional. |
| **Authentication & Authorization** | **100%** | JWT with mandatory `exp`/`sub`, multi-tenant isolation, and RBAC fully operational. |
| **Contract Stability** | **100%** | Pydantic schemas, validation boundaries, and HTTP status codes verified by 400 backend tests. |
| **Concurrency & Idempotency** | **100%** | Deduplication, `Idempotency-Key` headers, `execution_key` hashing, atomic upserts, and row-level locking active. |
| **Overall Integration Readiness** | **READY** | Proceed to Next.js frontend implementation upon milestone sign-off. |

