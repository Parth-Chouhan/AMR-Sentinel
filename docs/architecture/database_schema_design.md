# AMR Sentinel — Milestone 9.1
## Relational Database Schema Design: Normalized PostgreSQL Specification

**Document:** `docs/architecture/database_schema_design.md`  
**Milestone:** 9.1 — Software Architecture Audit  
**Date:** November 2026  
**Status:** Completed  
**Target Engine:** PostgreSQL 15+ (with native UUIDv4, JSONB, and B-tree/GIN indexing).  

---

## 1. Schema Design Principles & Scientific Safeguards

The AMR Sentinel relational schema enforces strict microbiological, epidemiological, and statistical data integrity safeguards:
1. **Separation of Quantitative AST Measurements:** MIC values (broth microdilution, mg/L) and disk diffusion zone diameters (agar disk diffusion, mm) are stored in **strictly separate, typed columns**. Under no circumstances are they merged into an untyped generic numeric field.
2. **Preservation of Raw Phenotypes:** Source-reported susceptibility phenotypes (`SUSCEPTIBLE`, `INTERMEDIATE`, `RESISTANT`, `NOT_DEFINED`) are preserved exactly as reported by the diagnostic facility. The platform **never silently reinterprets or overwrites** raw phenotypes.
3. **Explicit Date Precision Tracking:** Because real-world microbiological data often lack exact day-level collection dates, collection dates are accompanied by an explicit `DatePrecision` enumeration (`DAY`, `MONTH`, `YEAR`).
4. **Verified Laboratory Provenance:** AST observations are linked to a verified `Laboratory` entity, avoiding conflation with submitting sequencing centers or sample collectors.
5. **Decoupled Aggregation Rollups:** Individual transactional isolate records (`ast_observations`) are aggregated into monthly surveillance rollups (`monthly_ast_aggregates`) to feed the statistical CUSUM detector without scanning millions of raw rows on every surveillance sweep.
6. **Immutable Audit Trails:** Baseline decisions, expert overrides, and alert status transitions are recorded in an append-only `audit_events` table.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ LABORATORIES : owns
    ORGANIZATIONS ||--o{ USERS : employs
    USERS ||--o{ LABORATORY_MEMBERSHIPS : assigned
    LABORATORIES ||--o{ LABORATORY_MEMBERSHIPS : has
    
    LABORATORIES ||--o{ AST_OBSERVATIONS : tests
    ORGANISMS ||--o{ AST_OBSERVATIONS : identifies
    ANTIBIOTICS ||--o{ AST_OBSERVATIONS : evaluates
    TESTING_METHODS ||--o{ AST_OBSERVATIONS : applies
    TESTING_STANDARDS ||--o{ AST_OBSERVATIONS : interprets
    
    LABORATORIES ||--o{ MONTHLY_AST_AGGREGATES : aggregates
    ORGANISMS ||--o{ MONTHLY_AST_AGGREGATES : groups
    ANTIBIOTICS ||--o{ MONTHLY_AST_AGGREGATES : groups
    
    LABORATORIES ||--o{ BASELINE_ASSESSMENTS : evaluates
    ORGANISMS ||--o{ BASELINE_ASSESSMENTS : targets
    ANTIBIOTICS ||--o{ BASELINE_ASSESSMENTS : targets
    
    BASELINE_ASSESSMENTS ||--o{ DETECTION_RUNS : qualifies
    DETECTION_RUNS ||--o{ SURVEILLANCE_ALERTS : generates
    
    USERS ||--o{ AUDIT_EVENTS : triggers
```

---

## 3. Entity Specifications

### 3.1 Organization & User Management

#### `organizations`
- **Purpose:** Represents the healthcare network, hospital system, public health authority, or research institute managing one or more laboratories.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `name` (VARCHAR(255), NOT NULL, UNIQUE)
  - `code` (VARCHAR(50), NOT NULL, UNIQUE) — e.g., `APHP_PARIS`, `NHS_TRUST_01`
  - `country_code` (VARCHAR(3), NOT NULL) — ISO 3166-1 alpha-3
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
  - `updated_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)

#### `users`
- **Purpose:** User accounts for platform access, role-based authorization, and audit trail attribution.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `organization_id` (UUID, Foreign Key $\to$ `organizations.id`, NOT NULL)
  - `email` (VARCHAR(255), NOT NULL, UNIQUE)
  - `hashed_password` (VARCHAR(255), NOT NULL)
  - `full_name` (VARCHAR(255), NOT NULL)
  - `role` (VARCHAR(50), NOT NULL) — Enum: `GLOBAL_ADMIN`, `NETWORK_EPIDEMIOLOGIST`, `LAB_DIRECTOR`, `LAB_TECHNICIAN`
  - `is_active` (BOOLEAN, NOT NULL, default `TRUE`)
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
  - `updated_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Indexes:** `idx_users_email` (UNIQUE), `idx_users_org` (`organization_id`).

#### `laboratories`
- **Purpose:** Represents an individual diagnostic microbiology testing facility where AST is performed.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `organization_id` (UUID, Foreign Key $\to$ `organizations.id`, NOT NULL)
  - `lab_code` (VARCHAR(50), NOT NULL) — Unique identifier within the organization (e.g., `LAB_ICU_01`)
  - `name` (VARCHAR(255), NOT NULL)
  - `facility_type` (VARCHAR(50), NOT NULL) — Enum: `HOSPITAL_CLINICAL`, `REFERENCE_LAB`, `COMMUNITY_CLINIC`, `RESEARCH`
  - `country` (VARCHAR(100), NOT NULL)
  - `subregion` (VARCHAR(100), NULL) — State / Province / District
  - `city` (VARCHAR(100), NULL)
  - `is_active` (BOOLEAN, NOT NULL, default `TRUE`)
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Constraints:** UNIQUE (`organization_id`, `lab_code`).
- **Indexes:** `idx_labs_code` (`lab_code`), `idx_labs_org` (`organization_id`).

#### `laboratory_memberships`
- **Purpose:** Associative table mapping users to the specific laboratories they have permission to access or manage.
- **Fields:**
  - `id` (UUID, Primary Key)
  - `user_id` (UUID, Foreign Key $\to$ `users.id`, ON DELETE CASCADE, NOT NULL)
  - `laboratory_id` (UUID, Foreign Key $\to$ `laboratories.id`, ON DELETE CASCADE, NOT NULL)
  - `permission_level` (VARCHAR(50), NOT NULL) — Enum: `READ_ONLY`, `INGEST_DATA`, `MANAGE_ALERTS`, `ADMIN`
- **Constraints:** UNIQUE (`user_id`, `laboratory_id`).

---

### 3.2 Reference Data & Microbiology Metadata

#### `organisms`
- **Purpose:** Standardized bacterial species and lineage taxonomic dictionary.
- **Fields:**
  - `id` (UUID, Primary Key)
  - `tax_id` (INTEGER, NULL) — NCBI Taxonomy ID if available
  - `organism_group` (VARCHAR(100), NOT NULL) — e.g., `E.coli and Shigella`, `Klebsiella pneumoniae`
  - `scientific_name` (VARCHAR(255), NOT NULL, UNIQUE) — e.g., `Escherichia coli`, `Escherichia coli O25:H19`
  - `genus` (VARCHAR(100), NOT NULL)
  - `species` (VARCHAR(100), NOT NULL)
  - `subspecies_or_serotype` (VARCHAR(100), NULL)
- **Indexes:** `idx_organisms_name` (UNIQUE), `idx_organisms_group` (`organism_group`).

#### `antibiotics`
- **Purpose:** Standardized antimicrobial agents and drug class dictionary.
- **Fields:**
  - `id` (UUID, Primary Key)
  - `name` (VARCHAR(100), NOT NULL, UNIQUE) — Standard International Nonproprietary Name (e.g., `Meropenem`)
  - `code` (VARCHAR(20), NOT NULL, UNIQUE) — Standard abbreviation (e.g., `MEM`, `IPM`, `COL`)
  - `drug_class` (VARCHAR(100), NOT NULL) — e.g., `Carbapenems`, `Fluoroquinolones`, `Polymyxins`
  - `atc_code` (VARCHAR(20), NULL) — WHO ATC code
- **Indexes:** `idx_antibiotics_code` (UNIQUE), `idx_antibiotics_class` (`drug_class`).

#### `testing_methods`
- **Purpose:** Standardized catalog of antimicrobial susceptibility testing methods and automated platforms.
- **Fields:**
  - `id` (UUID, Primary Key)
  - `method_type` (VARCHAR(50), NOT NULL) — Enum: `BROTH_MICRODILUTION`, `DISK_DIFFUSION`, `AGAR_DILUTION`, `GRADIENT_STRIP`, `AUTOMATED_INSTRUMENT`
  - `platform_name` (VARCHAR(100), NOT NULL) — e.g., `Vitek 2`, `Sensititre`, `BD Phoenix`, `Manual Kirby-Bauer`
  - `manufacturer` (VARCHAR(100), NULL) — e.g., `bioMérieux`, `Thermo Fisher`, `Becton Dickinson`

#### `testing_standards`
- **Purpose:** Standardized clinical breakpoint authority and edition catalog.
- **Fields:**
  - `id` (UUID, Primary Key)
  - `standard_organization` (VARCHAR(50), NOT NULL) — Enum: `CLSI`, `EUCAST`, `FDA`, `NATIONAL`
  - `edition_version` (VARCHAR(50), NOT NULL) — e.g., `M100-S33 (2023)`, `v13.0 (2023)`
  - `publication_year` (INTEGER, NOT NULL)
- **Constraints:** UNIQUE (`standard_organization`, `edition_version`).

---

### 3.3 Transactional AST Observations & Monthly Aggregates

#### `ast_observations`
- **Purpose:** Granular isolate-level AST test records. Preserves full raw transactional provenance.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `laboratory_id` (UUID, Foreign Key $\to$ `laboratories.id`, NOT NULL)
  - `organism_id` (UUID, Foreign Key $\to$ `organisms.id`, NOT NULL)
  - `antibiotic_id` (UUID, Foreign Key $\to$ `antibiotics.id`, NOT NULL)
  - `testing_method_id` (UUID, Foreign Key $\to$ `testing_methods.id`, NULL)
  - `testing_standard_id` (UUID, Foreign Key $\to$ `testing_standards.id`, NULL)
  - `isolate_identifier` (VARCHAR(100), NOT NULL) — Laboratory specimen/isolate tracking code
  - `specimen_type` (VARCHAR(50), NULL) — Enum: `BLOOD`, `URINE`, `RESPIRATORY`, `WOUND`, `CSF`, `OTHER`
  - `collection_date` (DATE, NOT NULL) — Standardized date (normalized to first of month if year/month only)
  - `collection_date_precision` (VARCHAR(20), NOT NULL) — Enum: `DAY`, `YEAR_MONTH`, `YEAR`
  - `ast_test_date` (DATE, NULL) — Exact testing date when available
  - `measurement_sign` (VARCHAR(5), NULL) — e.g., `<=`, `>=`, `==`, `<`
  - `mic_value_mg_l` (NUMERIC(10, 4), NULL) — Quantitative MIC in mg/L (broth/agar dilution only)
  - `disk_zone_diameter_mm` (NUMERIC(5, 1), NULL) — Quantitative zone diameter in mm (disk diffusion only)
  - `raw_phenotype` (VARCHAR(20), NOT NULL) — Enum: `SUSCEPTIBLE`, `INTERMEDIATE`, `RESISTANT`, `NOT_DEFINED`
  - `is_interpretable` (BOOLEAN, NOT NULL) — `TRUE` if phenotype $\in \{\text{S}, \text{I}, \text{R}\}$, `FALSE` if `NOT_DEFINED`
  - `is_resistant` (BOOLEAN, NOT NULL) — `TRUE` if phenotype == `RESISTANT`, else `FALSE`
  - `is_epidemiological_duplicate` (BOOLEAN, NOT NULL, default `FALSE`) — Marked by deduplication rules
  - `data_source` (VARCHAR(100), NOT NULL) — e.g., `LIS_HL7_FEED`, `WHONET_EXPORT_CSV`, `NCBI_MICROBIGGE`
  - `batch_upload_id` (UUID, NULL) — Links to upload job
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Constraints:**
  - Check: `(mic_value_mg_l IS NOT NULL OR disk_zone_diameter_mm IS NOT NULL OR raw_phenotype IS NOT NULL)`
  - Check: `(mic_value_mg_l IS NULL OR mic_value_mg_l > 0)`
  - Check: `(disk_zone_diameter_mm IS NULL OR disk_zone_diameter_mm >= 6)`
- **Indexes:**
  - `idx_ast_lab_date` (`laboratory_id`, `collection_date`)
  - `idx_ast_lab_bug_drug` (`laboratory_id`, `organism_id`, `antibiotic_id`, `collection_date`)
  - `idx_ast_isolate` (`laboratory_id`, `isolate_identifier`)

#### `monthly_ast_aggregates`
- **Purpose:** Pre-aggregated monthly surveillance rollup per laboratory, organism, and antibiotic. This is the direct table consumed by the CUSUM and Baseline Integrity engines.
- **Fields:**
  - `id` (UUID, Primary Key)
  - `laboratory_id` (UUID, Foreign Key $\to$ `laboratories.id`, NOT NULL)
  - `organism_id` (UUID, Foreign Key $\to$ `organisms.id`, NOT NULL)
  - `antibiotic_id` (UUID, Foreign Key $\to$ `antibiotics.id`, NOT NULL)
  - `year_month` (VARCHAR(7), NOT NULL) — Format: `YYYY-MM` (e.g., `2024-03`)
  - `month_index` (INTEGER, NOT NULL) — Continuous integer time step $t$
  - `n_tested` (INTEGER, NOT NULL) — Total interpretable non-duplicate isolates tested ($n_t$)
  - `n_resistant` (INTEGER, NOT NULL) — Total resistant isolates ($r_t$)
  - `n_intermediate` (INTEGER, NOT NULL) — Total intermediate isolates
  - `n_susceptible` (INTEGER, NOT NULL) — Total susceptible isolates
  - `n_not_defined` (INTEGER, NOT NULL, default 0) — Excluded uninterpreted isolates
  - `raw_resistance_proportion` (NUMERIC(6, 5), NOT NULL) — $r_t / n_t$ (clamped to 0.0 if $n_t=0$)
  - `is_sparse_month` (BOOLEAN, NOT NULL) — `TRUE` if $n_t < 10$
  - `is_missing_month` (BOOLEAN, NOT NULL) — `TRUE` if $n_t == 0$
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
  - `updated_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Constraints:**
  - UNIQUE (`laboratory_id`, `organism_id`, `antibiotic_id`, `year_month`)
  - Check: `n_resistant <= n_tested`
  - Check: `n_tested = n_resistant + n_intermediate + n_susceptible`
- **Indexes:**
  - `idx_aggregates_lookup` (`laboratory_id`, `organism_id`, `antibiotic_id`, `month_index`)

---

### 3.4 Surveillance Baselines, Detection Runs, and Alerts

#### `baseline_assessments`
- **Purpose:** Stores the Phase I baseline integrity evaluation outcomes for a laboratory, organism, and antibiotic.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `laboratory_id` (UUID, Foreign Key $\to$ `laboratories.id`, NOT NULL)
  - `organism_id` (UUID, Foreign Key $\to$ `organisms.id`, NOT NULL)
  - `antibiotic_id` (UUID, Foreign Key $\to$ `antibiotics.id`, NOT NULL)
  - `calibration_start_month` (VARCHAR(7), NOT NULL) — `YYYY-MM`
  - `calibration_end_month` (VARCHAR(7), NOT NULL) — `YYYY-MM`
  - `calibration_months_count` (INTEGER, NOT NULL) — Default 12
  - `valid_months_count` (INTEGER, NOT NULL) — $T_{\text{valid}}$
  - `total_isolates_tested` (INTEGER, NOT NULL) — $N_{\text{cal}}$
  - `total_resistant_isolates` (INTEGER, NOT NULL) — $R_{\text{cal}}$
  - `baseline_probability` (NUMERIC(6, 5), NOT NULL) — $\hat{p}_0$ (clamped to $[0.005, 0.995]$)
  - `ci_lower_95` (NUMERIC(6, 5), NOT NULL) — Wilson lower bound
  - `ci_upper_95` (NUMERIC(6, 5), NOT NULL) — Wilson upper bound
  - `changepoint_detected` (BOOLEAN, NOT NULL)
  - `changepoint_p_value` (NUMERIC(8, 6), NULL) — Davies supremum $p$-value
  - `trend_detected` (BOOLEAN, NOT NULL)
  - `trend_p_value` (NUMERIC(8, 6), NULL) — Logistic regression Wald $p$-value
  - `integrity_status` (VARCHAR(20), NOT NULL) — Enum: `ACCEPTED`, `REVIEW`, `REJECTED`
  - `exclusion_reason` (TEXT, NULL) — Details if REJECTED
  - `is_override_approved` (BOOLEAN, NOT NULL, default `FALSE`) — For REVIEW streams
  - `override_approved_by_user_id` (UUID, Foreign Key $\to$ `users.id`, NULL)
  - `override_justification` (TEXT, NULL)
  - `override_timestamp` (TIMESTAMPTZ, NULL)
  - `assessed_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Indexes:**
  - `idx_baselines_lab_target` (`laboratory_id`, `organism_id`, `antibiotic_id`, `assessed_at` DESC)
  - `idx_baselines_status` (`integrity_status`)

#### `detection_runs`
- **Purpose:** Audit record of every surveillance sweep executed across a facility or network.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `laboratory_id` (UUID, Foreign Key $\to$ `laboratories.id`, NOT NULL)
  - `organism_id` (UUID, Foreign Key $\to$ `organisms.id`, NOT NULL)
  - `antibiotic_id` (UUID, Foreign Key $\to$ `antibiotics.id`, NOT NULL)
  - `baseline_assessment_id` (UUID, Foreign Key $\to$ `baseline_assessments.id`, NOT NULL)
  - `strategy_used` (VARCHAR(50), NOT NULL) — e.g., `INTEGRITY_GATED_CUSUM`, `REVIEW_OVERRIDE_CUSUM`
  - `delta_parameter` (NUMERIC(5, 3), NOT NULL, default 0.10)
  - `h_threshold_parameter` (NUMERIC(5, 2), NOT NULL, default 8.0)
  - `monitored_start_month` (VARCHAR(7), NOT NULL)
  - `monitored_end_month` (VARCHAR(7), NOT NULL)
  - `scored_months_count` (INTEGER, NOT NULL)
  - `total_alerts_raised` (INTEGER, NOT NULL)
  - `execution_runtime_seconds` (NUMERIC(8, 4), NOT NULL)
  - `executed_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Indexes:**
  - `idx_detection_runs_lab` (`laboratory_id`, `executed_at` DESC)

#### `surveillance_alerts`
- **Purpose:** Actionable early-warning alert records generated by CUSUM threshold exceedance ($S_t \ge h$).
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `detection_run_id` (UUID, Foreign Key $\to$ `detection_runs.id`, NOT NULL)
  - `laboratory_id` (UUID, Foreign Key $\to$ `laboratories.id`, NOT NULL)
  - `organism_id` (UUID, Foreign Key $\to$ `organisms.id`, NOT NULL)
  - `antibiotic_id` (UUID, Foreign Key $\to$ `antibiotics.id`, NOT NULL)
  - `alert_month` (VARCHAR(7), NOT NULL) — Month $t$ where alarm triggered (`YYYY-MM`)
  - `cusum_score` (NUMERIC(8, 4), NOT NULL) — $S_t \ge 8.0$
  - `observed_n_tested` (INTEGER, NOT NULL) — $n_t$
  - `observed_n_resistant` (INTEGER, NOT NULL) — $r_t$
  - `observed_proportion` (NUMERIC(6, 5), NOT NULL) — $r_t / n_t$
  - `baseline_probability` (NUMERIC(6, 5), NOT NULL) — $\hat{p}_0$
  - `target_shift_delta` (NUMERIC(5, 3), NOT NULL) — $\delta = 0.10$
  - `alert_status` (VARCHAR(30), NOT NULL, default `NEW`) — Enum: `NEW`, `ACKNOWLEDGED`, `UNDER_INVESTIGATION`, `RESOLVED_OUTBREAK`, `FALSE_ALARM_ARTIFACT`
  - `acknowledged_by_user_id` (UUID, Foreign Key $\to$ `users.id`, NULL)
  - `acknowledged_at` (TIMESTAMPTZ, NULL)
  - `investigation_notes` (TEXT, NULL)
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
  - `updated_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Indexes:**
  - `idx_alerts_lab_status` (`laboratory_id`, `alert_status`)
  - `idx_alerts_month` (`alert_month`)
  - `idx_alerts_created` (`created_at` DESC)

#### `audit_events`
- **Purpose:** Append-only log recording security, administrative, and clinical review operations for compliance and governance.
- **Fields:**
  - `id` (UUID, Primary Key, default `gen_random_uuid()`)
  - `user_id` (UUID, Foreign Key $\to$ `users.id`, NULL) — NULL if system/cron automated job
  - `event_type` (VARCHAR(100), NOT NULL) — e.g., `BASELINE_REVIEW_OVERRIDE`, `ALERT_ACKNOWLEDGED`, `AST_BATCH_UPLOAD`, `LAB_REGISTERED`
  - `resource_type` (VARCHAR(50), NOT NULL) — e.g., `baseline_assessments`, `surveillance_alerts`
  - `resource_id` (UUID, NOT NULL)
  - `ip_address` (VARCHAR(45), NULL)
  - `payload_diff` (JSONB, NULL) — Captures state before/after operation
  - `created_at` (TIMESTAMPTZ, NOT NULL, default `CURRENT_TIMESTAMP`)
- **Indexes:**
  - `idx_audit_resource` (`resource_type`, `resource_id`)
  - `idx_audit_user` (`user_id`, `created_at` DESC)
  - `idx_audit_event_type` (`event_type`)
