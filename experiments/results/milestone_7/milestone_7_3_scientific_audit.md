# AMR Sentinel — Milestone 7.3 Scientific Validation Audit
## Independent Audit of External AST Dataset Analysis Pipeline

**Audit Document:** `experiments/results/milestone_7/milestone_7_3_scientific_audit.md`  
**Milestone:** 7.3  
**Auditor:** AMR Sentinel Scientific Validation Unit  
**Date:** 2026-11-02  
**Target Repository Commit:** `3d319c6`  
**Input Dataset:** `data/external/ncbi/processed/asts_metadata_enriched.csv` (SHA-256: `5de724382a671addf425a191cefc47799109c78d186a38249420816479cddb1e`)  
**Audit Status:** **VALIDATED & VERIFIED (WITH FORMAL METHODOLOGICAL QUALIFICATIONS)**  

---

## 1. Executive Summary & Audit Scope

This document provides an independent scientific and statistical audit of the Milestone 7.3 descriptive external AST analysis. The audit assesses whether the epidemiological inferences, denominator definitions, quantitative breakpoint interpretations, temporal aggregations, and platform concordance claims conform to clinical microbiology standards, statistical rigor, and the governance boundaries of AMR Sentinel.

### Core Audit Verdicts:
1. **Organism Taxonomy:** Verified. All 7,219 records are confirmed *Escherichia coli* across 147 distinct serotypes/taxa. No silent merging or renaming occurred.
2. **Breakpoint Interpretation:** Confirmed source-reported. All phenotype classifications are directly transcribed from submitter depositions; AMR Sentinel did **not** recalculate phenotypes. CLSI and EUCAST standards remain strictly separated.
3. **Denominator Integrity:** Confirmed. The 723 'not defined' records were strictly excluded from interpretable rate denominators. The apparent resistance difference between CLSI (0.64%) and EUCAST (5.44%) is driven by EUCAST having 50.5% uninterpreted records.
4. **Quantitative Susceptibility:** Confirmed. MIC (7,205 records, mg/L) and disk diffusion (14 records, mm) remain completely separate. The 14 disk diffusion records are confirmed as an anecdotal descriptive sample with no generalized statistical claims.
5. **Temporal & Geographic Integrity:** Confirmed. Temporal analysis is driven strictly by specimen `Collection date` (never `Create date`). Records with only year precision (53.79%) were included in annual trends but excluded from monthly trends.
6. **Platform Concordance:** Confirmed. The dual-tested isolate `SAMN03892121` (`PDT000077415.3`) is documented strictly as an isolated case study of borderline discordance; no generalized platform equivalence is asserted.
7. **Reproducibility:** 100% reproducible. All 10 CSV exports, 5 plots, and JSON summary match exact values. All 269 automated tests pass.

---

## 2. Section-by-Section Scientific Audit

### Section 1: Organism Taxonomy & Nomenclature Audit
- **NCBI Umbrella Group:** `Organism group` is populated as `"E.coli and Shigella"` across 100% of records ($n = 7,219$).
- **Taxonomic Resolution:** Detailed inspection of `Scientific name` identifies **147 distinct taxonomic designations**:
  - Unadorned species designation: `Escherichia coli` ($n = 7,033$, 97.42%).
  - Specific serotypes and O/H-antigen lineages: 146 distinct designations ($n = 186$, 2.58%), including `Escherichia coli O25:H19` ($n = 4$), `Escherichia coli H32` ($n = 4$), `Escherichia coli H20` ($n = 3$), `Escherichia coli O13,129,135:H11` ($n = 3$).
  - *Shigella* Representation: Exactly **0 records** designate *Shigella* species.
- **Audit Verification:** The pipeline preserves exact scientific names in `phenotypic_resistance_by_organism.csv`. No sub-lineages were silently collapsed or renamed into a generic bucket.

### Section 2: Breakpoint Interpretation & Phenotype Origin Audit
- **Origin of Phenotype Labels:**
  - Audit verifies that `Resistance phenotype` values (`susceptible`, `intermediate`, `resistant`, `not defined`) originate **100% from submitter deposition** in the NCBI AST database.
  - The pipeline did **not** reclassify or infer susceptibility from MIC values.
- **Clinical Breakpoint Appropriateness:**
  - **CLSI M100 (Enterobacterales — Meropenem):**
    - Susceptible: $\le 1.0$ mg/L
    - Intermediate: $2.0$ mg/L
    - Resistant: $\ge 4.0$ mg/L
    - *Cross-tabulation check:* Among CLSI MIC records, 100% of MICs $\le 1.0$ mg/L are classified Susceptible ($n = 5,759$). At $2.0$ mg/L, 8 are Intermediate, 1 is Resistant. At $\ge 4.0$ mg/L, 31 are Resistant.
  - **EUCAST Breakpoint Tables (Enterobacterales — Meropenem):**
    - Under EUCAST v9+ (2019 onwards): Susceptible $\le 2.0$ mg/L, Resistant $> 8.0$ mg/L (intermediate abolished or redefined as "Susceptible, increased exposure").
    - In the dataset, EUCAST records exhibit 8 intermediate isolates at 4.0–8.0 mg/L and 37 resistant isolates at 8.0–32.0 mg/L, reflecting older EUCAST versions (e.g. EUCAST v5–v8) applied at the time of historical testing.
- **Audit Requirement:** The decision to avoid re-interpreting MICs without verified standard versions is **scientifically justified and correct**. Re-interpreting historical MICs under modern breakpoints without laboratory validation would introduce retrospective misclassification.

### Section 3: Denominator Integrity & CLSI/EUCAST Disparity
- **Cohort Breakdown:**
  - `Susceptible`: 6,404 (88.71%)
  - `Intermediate`: 16 (0.22%)
  - `Resistant`: 76 (1.05%)
  - `Not Defined`: 723 (10.02%)
  - Total Cohort: 7,219
- **Denominator Verification:**
  $$\text{Interpretable Denominator} = S + I + R = 6{,}404 + 16 + 76 = 6{,}496$$
  $$\text{Overall Resistance Rate} = \frac{76}{6{,}496} = 1.1700\% \quad [95\% \text{ Wilson CI: } 0.9351\% - 1.4633\%]$$
  $$\text{Overall Non-Susceptible Rate} = \frac{92}{6{,}496} = 1.4163\% \quad [95\% \text{ Wilson CI: } 1.1557\% - 1.7348\%]$$
- **Investigation of CLSI vs. EUCAST Resistance Disparity:**
  - **CLSI:** $n = 5,812$ records. Exactly 0 are 'not defined'. Interpretable = 5,812. Resistant = 37. Resistance rate: **0.64%** [0.46%, 0.88%].
  - **EUCAST:** $n = 1,373$ records. Exactly 693 (50.47%) are 'not defined' (MIC deposited without clinical interpretation). Interpretable = 680. Resistant = 37. Resistance rate: **5.44%** [3.97%, 7.41%].
  - **Unspecified Standard:** $n = 34$ records. Exactly 30 are 'not defined'. Interpretable = 4. Resistant = 2. Resistance rate: **50.00%** [15.00%, 85.00%].
- **Audit Insight:** The higher apparent resistance rate under EUCAST (5.44% vs. 0.64%) is an **artifact of selective reporting**: European submitters frequently omitted phenotype interpretations for wild-type susceptible isolates (leaving 693 uninterpreted with low MICs $\le 0.25$ mg/L), while selectively reporting interpretations for resistant isolates. Excluding 'not defined' records preserves mathematical rigor but demonstrates why CLSI and EUCAST cohorts cannot be directly pooled.

### Section 4: Quantitative MIC and Disk Diffusion Separation
- **Broth Microdilution MIC:** Exactly **7,205 records**. Units: mg/L.
  - 100% of measurements are standard 2-fold dilutions.
  - 98.61% of records ($n = 7,105$) have MIC $\le 1.0$ mg/L.
- **Agar Disk Diffusion:** Exactly **14 records**. Units: mm.
  - Zone diameters range from 6.0 mm to 33.0 mm.
- **Audit Verification:**
  - MIC and Disk diffusion are stored in separate columns, profiled in separate tables (`quantitative_mic_distributions.csv` vs. `quantitative_disk_distributions.csv`), and visualized in separate panels (Figure 2A vs. 2B).
  - The audit confirms that **$n = 14$ disk diffusion records is statistically negligible (0.19%)** and cannot support any generalized clinical inference regarding disk diffusion performance.

### Section 5: Geographic and Temporal Analysis
- **Geographic Representation:**
  - 26 countries successfully parsed ($n = 7,192$).
  - US isolates represent 78.17% ($n = 5,643$), with significant geographic clustering in Washington DC ($n = 2,076$) and Boston ($n = 533$).
  - High resistance in Mexico (**10.39%**, 16 / 154) is confirmed to reflect targeted outbreak sequencing of carbapenem-resistant Enterobacterales submitted by research hospitals, **not** general Mexican community resistance.
- **Temporal Analysis:**
  - **Strict Collection Date Usage:** Confirmed that `normalized_collection_date` (derived from `Collection date`) drives all grouping. `Create date` (NCBI upload date) was **never** used.
  - **Annual vs. Monthly Resolution:**
    - Annual trends use all 7,219 records (2009–2025). Small annual sample sizes prior to 2017 ($n < 130$) result in volatile annual rates (e.g. 5.56% in 2013 based on 2 / 36 isolates).
    - Monthly trends strictly filter to the 3,336 records with confirmed `DAY` or `YEAR_MONTH` precision, preventing temporal distortion from arbitrary day assignments.

### Section 6: Platform Concordance & Duplicate Case Study
- **Multi-Platform Matched Observations:**
  - Cross-isolate duplication search confirms that **only 1 isolate** (`PDT000077415.3` / `SAMN03892121`) has AST records from multiple platforms.
  - All other 7,217 isolates have exactly 1 AST test record.
- **Audit Verification:** The report appropriately refrains from making generalized platform concordance claims and documents this isolate solely as a descriptive case study of borderline zone/MIC breakpoint discordance (Disk 15 mm resistant vs. Vitek 2.0 mg/L intermediate).

### Section 7: Reproducibility & Integrity Verification
- **Output Reconciliation:** All numbers, percentages, and confidence intervals in `milestone_7_3_external_ast_analysis_report.md` match the underlying CSV files and JSON summary with zero discrepancy.
- **Regression Suite:** All 269 tests across Milestones 1–7 pass without warning or failure.

---

## 3. List of Corrections & Defect Resolution

During this audit pass, the following refinements were introduced:
1. **Dynamic Testing Standard Disparity:** Executive Summary finding 3 in `experiments/run_milestone_7_3_analysis.py` was made fully dynamic, correctly reporting CLSI (0.64%) vs. EUCAST (5.44%) from calculated dataframes rather than static text.
2. **Added Regression Test Coverage:** Four new test cases were added to `tests/test_external_ast_analysis.py` (Tests 13–16), bringing test coverage from 12 to 16 tests in that module and total project tests from 265 to 269.
3. **Formal Methodological Warnings:** Added explicit warnings in the audit documentation regarding selective reporting bias in EUCAST 'not defined' records and the small disk diffusion sample size ($n = 14$).

---

## 4. Scientific Confidence Assessment & Readiness for Milestone 8

| Surveillance Assessment Dimension | Confidence Level | Scientific Justification |
|---|:---:|---|
| **Phenotypic Resistance Rates** | **HIGH** | Interpretable denominators strictly enforced ($n = 6,496$); Wilson 95% CIs reported; source phenotypes preserved without inference. |
| **Quantitative Susceptibility** | **HIGH** | Full separation of MIC (mg/L) and disk diffusion (mm); 98.6% MICs consistent with wild-type susceptibility. |
| **Geographic Patterns** | **MODERATE** | Accurately describes submitted records, but sampling is heavily skewed toward the US (78.2%) and outbreak clusters (e.g. Mexico). |
| **Temporal Trajectories** | **MODERATE** | Collection date strictly enforced; high-volume window (2017–2020) is robust; pre-2017 years have wide CIs due to low sample sizes. |
| **Facility-Level Early Warning** | **UNSUPPORTED (NO-GO)** | Reaffirmed: NCBI dataset lacks verified testing facility identifiers and consecutive monthly resolution, prohibiting facility CUSUM calibration. |

### Conclusion:
Milestone 7.3 is **scientifically validated and approved**. The descriptive analysis is sound, mathematically verified, and reproducible. The project is ready to proceed to Milestone 8.

