# AMR Sentinel — Minimum Data Specification
## Future Laboratory-Level Validation of Facility-Specific Resistance Monitoring

**Document:** `experiments/results/milestone_8/future_laboratory_data_specification.md`  
**Milestone:** 8.4  
**Date:** November 2026  
**Status:** Completed  
**Purpose:** Define the minimum data requirements that a prospective real-world AST dataset must satisfy to enable valid evaluation of the AMR Sentinel laboratory-specific CUSUM detector.

---

## 1. Background and Motivation

Milestones 1–6 of AMR Sentinel demonstrated the experimental performance of laboratory-specific binomial CUSUM using entirely synthetic data. The external NCBI dataset investigated in Milestones 7.1–7.3 was found to have **zero verified AST-testing laboratory identifiers** (0.00% of 7,219 records), making it impossible to validate facility-specific CUSUM with that data source.

This specification defines the exact data that **must** be present in any future real-world dataset before the AMR Sentinel methodology can be applied, evaluated, or published as validated on real data.

The specification is purposefully conservative. Each required field is listed with its justification. Any dataset that cannot satisfy a CRITICAL-level requirement cannot support laboratory-specific CUSUM evaluation.

---

## 2. Required Identifiers

### 2.1 Verified Laboratory Identifier

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `laboratory_id` | Opaque persistent identifier (e.g., anonymized facility code) | **CRITICAL** | The CUSUM baseline p₀ and control chart are computed per laboratory. Without a stable, verified identifier, observations cannot be attributed to a specific facility. Proxy fields (submitting organization, sequencing center, collection site) are insufficient substitutes. |
| `laboratory_verification_method` | Enumerated: DIRECT_LINK / INSTITUTIONAL_AGREEMENT / AUDIT_VERIFIED | **CRITICAL** | Must document how the laboratory identity was verified. Self-reported organizational names are not acceptable; laboratory identity must be confirmed through direct data linkage, formal data sharing agreement, or independent audit. |
| `laboratory_type` | Enumerated: HOSPITAL_CLINICAL / REFERENCE_LABORATORY / PUBLIC_HEALTH_LABORATORY / RESEARCH | RECOMMENDED | Documents the facility type to allow stratified analysis by laboratory function. Reference laboratories may serve aggregated patient populations and require population-adjusted baselines. |

### 2.2 Isolate and Patient Identifiers

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `isolate_id` | Unique persistent identifier within the laboratory | **CRITICAL** | Required to detect and remove duplicate isolates (same patient, same specimen type, within epidemiological duplicate window). Failure to remove duplicates inflates monthly counts and biases resistance rates. |
| `patient_episode_id` | Anonymized patient-episode key | RECOMMENDED | Allows application of duplicate-isolate rules (e.g., one isolate per patient per species per 30-day window) to prevent double-counting in surveillance numerators. |
| `specimen_type` | Enumerated: BLOOD / URINE / RESPIRATORY / WOUND / OTHER | RECOMMENDED | Specimen type affects clinical interpretation of resistance rates. Bloodstream infection isolates typically represent more clinically significant resistance than urine colonizers. |

---

## 3. Required Date Fields

### 3.1 Collection Date

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `collection_date` | ISO 8601 date (`YYYY-MM-DD`) | **CRITICAL** | The collection date anchors each isolate to a specific surveillance month. Year-only dates (as in 53.79% of NCBI records) cannot be assigned to a specific monthly surveillance window. Day-level precision is required for monthly CUSUM. |
| `collection_date_precision` | Enumerated: DAY / MONTH / YEAR | **CRITICAL** | Distinguishes records with full date precision from those with partial precision. Records without day-level precision must be excluded from monthly baseline computation. |

### 3.2 AST Test Date

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `ast_test_date` | ISO 8601 date (`YYYY-MM-DD`) | **CRITICAL** | The surveillance CUSUM tracks when the resistance result was generated, not when the specimen was collected. A multi-week gap between collection and testing (e.g., in reference laboratory batching) may misattribute a resistance event to the wrong surveillance month if collection date is used instead. |
| `ast_result_reporting_date` | ISO 8601 date (`YYYY-MM-DD`) | RECOMMENDED | Captures the date the result was available to clinical or surveillance systems. Useful for detecting reporting delays that affect actionable alert timeliness. |

---

## 4. Required AST Measurement Information

### 4.1 Measurement Value and Units

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `mic_mg_per_l` | Numeric (decimal), mg/L | **CRITICAL** (if MIC method) | The quantitative measurement used to derive the susceptibility phenotype. Required to re-verify phenotype assignments and to detect measurement drift over time (e.g., mode changes). |
| `disk_diameter_mm` | Numeric (integer), mm | **CRITICAL** (if disk diffusion method) | Disk diffusion measurement. Must be recorded in a separate field from MIC; units cannot be mixed. |
| `measurement_units` | Enumerated: MG_PER_L / MM | **CRITICAL** | Unambiguous unit declaration to prevent erroneous cross-method computation. |

### 4.2 AST Method and Platform

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `ast_method` | Enumerated: BROTH_MICRODILUTION / AGAR_DILUTION / DISK_DIFFUSION / GRADIENT_STRIP / AUTOMATED_PANEL | **CRITICAL** | Different methods have different reproducibility characteristics and applicable breakpoints. Pooling methods without stratification invalidates resistance rate estimates. |
| `testing_platform` | Text (manufacturer and instrument name) | **CRITICAL** | Platform-specific MIC range limits, calibration tolerances, and breakpoint tables differ. The testing platform is required to identify the applicable breakpoint table and version. |
| `testing_platform_version` | Text (firmware or reagent panel version) | RECOMMENDED | Panel and firmware versions affect MIC reproducibility. Required for prospective analysis of method changes as a source of surveillance artifact. |
| `antibiotic` | Text (INN name) and drug class | **CRITICAL** | Must unambiguously identify the antimicrobial agent tested. Abbreviated names (e.g., "MEM" vs "IMP") must be resolved to International Nonproprietary Names. |
| `antibiotic_concentration_range_tested` | Text (e.g., "0.06 to 16 mg/L") | RECOMMENDED | Documents whether the tested concentration range is sufficient to precisely measure resistant isolates (MICs above range maximum are recorded as "> max" and introduce censoring). |

### 4.3 Breakpoint Standard and Version

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `testing_standard` | Enumerated: CLSI / EUCAST / OTHER | **CRITICAL** | CLSI and EUCAST breakpoints differ for many species-drug combinations. Phenotype classifications are only valid relative to the stated standard. |
| `testing_standard_version` | Text (e.g., "CLSI M100-S30" or "EUCAST v14.0 2024") | **CRITICAL** | Breakpoints change between standard versions. Applying modern breakpoints to historical MIC measurements (or vice versa) introduces retrospective misclassification. Historical AST data must be interpreted under the version in force at the time of testing. |
| `breakpoint_susceptible_max_mg_per_l` | Numeric | RECOMMENDED | Documents the specific breakpoint applied, enabling independent verification of phenotype-MIC concordance. |
| `breakpoint_resistant_min_mg_per_l` | Numeric | RECOMMENDED | Documents the specific resistant threshold applied. |

### 4.4 Source Phenotype

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `source_phenotype` | Enumerated: SUSCEPTIBLE / INTERMEDIATE / RESISTANT / NOT_DEFINED | **CRITICAL** | The phenotype classification as reported by the testing laboratory. Must be preserved as-reported without modification. AMR Sentinel does not reclassify source phenotypes. |
| `phenotype_interpretation_source` | Enumerated: LABORATORY_REPORTED / ALGORITHM_DERIVED / EXTERNAL_CLASSIFICATION | **CRITICAL** | Distinguishes phenotypes reported directly by the testing laboratory from those derived by automated clinical decision support systems or post-hoc reclassification algorithms. |

---

## 5. Required Quality and Coverage Information

### 5.1 Monthly Testing Volume

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `monthly_total_tested` | Integer | **CRITICAL** | The CUSUM baseline p₀ is estimated from monthly totals. Without the denominator (total isolates tested per organism-antibiotic pair per month per laboratory), resistance counts cannot be converted to proportions. Incomplete denominators bias CUSUM statistics. |
| `monthly_interpretable_count` | Integer | **CRITICAL** | The number of isolates with a definitive S/I/R classification in the month. Required to compute resistance proportions when 'not defined' records are present. |

### 5.2 Completeness Indicators

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `reporting_completeness_indicator` | Enumerated: COMPLETE / PARTIAL / UNKNOWN | **CRITICAL** | Documents whether the laboratory submitted all AST results for the period or only a subset (e.g., resistant isolates only). Incomplete reporting biases resistance rates upward. |
| `missing_data_flag` | Boolean | **CRITICAL** | Indicates whether any required fields are missing for this record. Records with missing CRITICAL-level fields should be excluded from CUSUM computation, not silently included with imputed values. |
| `duplicate_flag` | Boolean | RECOMMENDED | Indicates whether this record is a within-patient epidemiological duplicate based on the applicable duplicate definition (organism, specimen type, time window). Duplicates should be excluded from surveillance numerators. |
| `baseline_period_flag` | Enumerated: BASELINE / MONITORING | RECOMMENDED | Distinguishes records used to estimate the facility baseline p₀ from records in the prospective monitoring period. Baseline and monitoring periods must not overlap. |

### 5.3 Methodology Change Tracking

| Field | Format | Requirement Level | Justification |
|:---|:---|:---|:---|
| `methodology_change_date` | ISO 8601 date or NULL | RECOMMENDED | Records the date on which the laboratory changed testing platform, AST method, or testing standard. Methodology changes invalidate historical baselines and require baseline re-estimation. |
| `methodology_change_type` | Text (description of change) | RECOMMENDED | Describes the nature of the methodology change (platform upgrade, standard version update, antibiotic panel change). Required to assess whether a CUSUM signal is attributable to a real resistance change or a measurement artifact. |

---

## 6. Minimum Dataset Characteristics for CUSUM Evaluation

Beyond individual record fields, the aggregate dataset must satisfy these structural requirements:

| Requirement | Minimum Standard | Justification |
|:---|:---|:---|
| **Baseline period length** | ≥ 12 consecutive monthly observation windows per laboratory | AMR Sentinel uses 12-month baseline calibration (Milestone 3 configuration). Shorter baselines produce unreliable p₀ estimates. |
| **Minimum monthly volume** | ≥ 10 interpretable isolates per organism-antibiotic pair per month per laboratory | Below 10 monthly observations, monthly resistance proportions are extremely volatile. The binomial CUSUM loses power for very small monthly counts. |
| **Number of laboratories** | ≥ 5 independent facilities | Network-level sensitivity estimates require multiple facilities. Single-facility data cannot support network evaluation claims. |
| **Consecutive observation windows** | No more than 1 missed month per laboratory per 12-month window | Gaps in monthly surveillance data violate the sequential continuity assumption of CUSUM. More than one consecutive gap per year requires baseline re-initialization. |
| **Stable antibiotic and organism scope** | Fixed organism group and antibiotic across the full dataset | Mixed organism or antibiotic scope across records requires stratification and prevents pooled baseline estimation. |
| **Independent verification of resistance events** | ≥ 1 independent confirmation method for resistance phenotype (e.g., MIC re-test or whole-genome resistance gene confirmation) | Required before shift detection events are counted as true positives in validation studies. |

---

## 7. Summary of Critical vs. Recommended Fields

| Priority | Fields |
|:---|:---|
| **CRITICAL** (dataset cannot be used without these) | `laboratory_id`, `laboratory_verification_method`, `isolate_id`, `collection_date`, `collection_date_precision`, `ast_test_date`, `mic_mg_per_l` or `disk_diameter_mm`, `measurement_units`, `ast_method`, `testing_platform`, `antibiotic`, `testing_standard`, `testing_standard_version`, `source_phenotype`, `phenotype_interpretation_source`, `monthly_total_tested`, `monthly_interpretable_count`, `reporting_completeness_indicator`, `missing_data_flag` |
| **RECOMMENDED** (substantially improves analysis quality) | `laboratory_type`, `patient_episode_id`, `specimen_type`, `ast_result_reporting_date`, `testing_platform_version`, `antibiotic_concentration_range_tested`, `breakpoint_susceptible_max_mg_per_l`, `breakpoint_resistant_min_mg_per_l`, `duplicate_flag`, `baseline_period_flag`, `methodology_change_date`, `methodology_change_type` |

---

## 8. Comparison: NCBI Dataset vs. This Specification

| Specification Requirement | NCBI Dataset Status | Gap |
|:---|:---|:---|
| Verified laboratory identifier | **ABSENT (0.00%)** | CRITICAL GAP |
| Laboratory verification method | **ABSENT** | CRITICAL GAP |
| Isolate identifier | Present (PDT accession) | Satisfied |
| Collection date (day-level) | Partial: 42.27% day-level, 53.79% year-only | PARTIAL — day-level precision requirement not met for 53.79% |
| AST test date | **ABSENT** (only collection date and NCBI upload date available) | CRITICAL GAP |
| MIC value | Present for 7,205/7,219 records | Satisfied |
| Testing platform | Present but 14.32% UNSPECIFIED | PARTIAL |
| Testing standard | Present (CLSI/EUCAST/UNSPECIFIED) | PARTIAL |
| Testing standard version | **ABSENT** | CRITICAL GAP |
| Source phenotype | Present | Satisfied |
| Monthly testing volume denominator | **ABSENT** | CRITICAL GAP |
| Reporting completeness indicator | **ABSENT** | CRITICAL GAP |
| Methodology change tracking | **ABSENT** | CRITICAL GAP |

**Conclusion:** The NCBI dataset is missing 6 of 19 CRITICAL-level requirements. It cannot be used to validate laboratory-specific CUSUM, even with creative interpretation of available fields.
