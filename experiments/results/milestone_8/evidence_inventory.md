# AMR Sentinel — Milestone 8.1: Research Evidence Inventory
## Comprehensive Systematic Inventory and Scientific Verification of Milestones 1–7

**Document:** `experiments/results/milestone_8/evidence_inventory.md`  
**Milestone:** 8.1 (Evidence Inventory & Ground-Truth Audit)  
**Date:** 2026-11-02  
**Target Repository:** `c:\Users\Administrator\Downloads\AMR Sentinel`  
**Repository Git Checkpoint:** `da9dd95`  
**Current Test Suite Baseline:** **269 passing tests** (0 failures, 0 errors, 15.90s execution time)  
**Status:** **AUTHORITATIVE & GROUNDED IN REPOSITORY ARTIFACTS**  

---

## 1. Executive Summary

Milestone 8.1 establishes the authoritative, empirical inventory of all research evidence generated across the seven preceding milestones of the AMR Sentinel research initiative. 

AMR Sentinel investigates whether combining laboratory-specific binomial Cumulative Sum (CUSUM) sequential change detection with pre-surveillance baseline integrity screening improves the statistical reliability of antimicrobial resistance (AMR) early-warning surveillance compared with conventional fixed-threshold alerting.

This inventory audits **75 primary repository artifacts**, verifying all reported quantitative metrics directly against underlying data files, experiment execution scripts, regression test suites, and cryptographic checksums. 

### Critical Evidence Epistemology:
To preserve scientific validity, this inventory strictly partitions findings into three mutually exclusive evidential tiers:
1. **Tier A — Demonstrated Synthetic Experimental Evidence:** Rigorously proven through Monte Carlo synthetic simulation across 15 stress scenarios, 30 independent pseudo-random evaluation seeds (450 paired dataset runs, 1,800 strategy evaluations), and 269 automated unit/integration tests.
2. **Tier B — Observed External Observational Evidence:** Empirically characterized through 7,219 real-world sequence-linked Meropenem AST records from the NCBI Pathogen Detection database.
3. **Tier C — Unresolved / Undemonstrated Real-World Hypotheses:** Capabilities that **cannot** be claimed as clinically validated because public genomic repositories lack verified hospital laboratory identifiers and fine-grained daily/weekly testing series.

---

## 2. Milestone-by-Milestone Evidence Inventory

```
+----------------------------------------------------------------------------------------------------+
| REPOSITORY ARCHITECTURE & EVIDENCE MAP                                                             |
+-------------+---------------------------------------+-------------------------+--------------------+
| Milestone   | Focus Area                            | Primary Artifact Path   | Evidence Type      |
+-------------+---------------------------------------+-------------------------+--------------------+
| Milestone 1 | Synthetic Surveillance Generation     | data/synthetic/         | Synthetic Exp.     |
| Milestone 2 | Fixed-Threshold Alerting Benchmark    | data/synthetic/         | Synthetic Exp.     |
| Milestone 3 | Binomial CUSUM & Baseline Estimation  | data/synthetic/         | Synthetic Exp.     |
| Milestone 4 | Synthetic Stress Testing Framework   | data/synthetic/         | Synthetic Exp.     |
| Milestone 5 | Baseline Integrity & Calibration      | experiments/results/    | Methodological     |
| M 5.1 Audit | Scientific Audit of Baseline Engine   | experiments/results/    | Scientific Audit   |
| Milestone 6 | Integrated Experimental Evaluation    | experiments/results/m6/ | Synthetic Exp.     |
| M 6.0 Audit | Scientific Audit of Integrated Runs   | experiments/results/m6/ | Scientific Audit   |
| M 7.1 Feas. | Real-World AMR Dataset Discovery      | experiments/results/m7/ | Observational Feas |
| M 7.2 Recov | NCBI BioSample Metadata Recovery      | data/external/ncbi/     | Observational Rec  |
| M 7.3 Anal. | Descriptive External AST Analysis     | experiments/results/m7/ | Observational Stat |
| M 7.3 Audit | Scientific Validation Audit           | experiments/results/m7/ | Scientific Audit   |
+-------------+---------------------------------------+-------------------------+--------------------+
```

### Milestone 1: Synthetic Data Generation Engine
- **Core Research Question:** Can synthetic AMR surveillance data accurately emulate heterogeneous monthly testing volumes, varying laboratory baseline resistance probabilities, and abrupt resistance shifts?
- **Primary Source Code:** [`src/generator.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/generator.py), [`src/validator.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/validator.py), [`experiments/generate_dataset.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/generate_dataset.py).
- **Primary Output Artifacts:**
  - `data/synthetic/observations_stable.csv` (10 labs, 36 months, 360 observations, 8,750 bytes).
  - `data/synthetic/observations_shift.csv` (10 labs, 36 months, 360 observations, 12,035 bytes).
  - `data/synthetic/metadata_stable.json` (Seed 42, $\alpha=2.0, \beta=20.0$, volume mean=100.0).
  - `data/synthetic/metadata_shift.json` (Change-point month 24, shift $\delta = +0.15$).
  - `data/synthetic/validation_report.txt` (Data integrity confirmation, 0 missing or corrupted values).
- **Verified Quantitative Findings:**
  - Baseline resistance probabilities $p_{0,i} \sim \text{Beta}(2, 20)$, yielding realistic low baselines (mean $\sim 9.1\%$).
  - Monthly testing volumes $n_{it} \sim \text{Poisson}(100)$, ranging between 65 and 145 isolates per laboratory-month.
  - In shift scenarios, resistance probability increases by $\delta = +0.15$ at $t \ge 24$ (e.g., $p_{0,i} = 0.08 \to 0.23$).
  - Generated datasets strictly isolate ground-truth metadata (`p_baseline`, `change_point`) from the observation stream to prevent data leakage.
- **Status:** **FROZEN**.

---

### Milestone 2: Fixed-Threshold Detection Benchmark
- **Core Research Question:** What is the performance profile and vulnerability of standard epidemiological fixed-threshold alerting (e.g., alerting when monthly sample proportion exceeds 15% or 20%)?
- **Primary Source Code:** [`src/detector_threshold.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/detector_threshold.py), [`experiments/run_threshold_detector.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_threshold_detector.py).
- **Primary Output Artifacts:**
  - `data/synthetic/detection_results_stable.csv` (360 scored observations, threshold = 0.15).
  - `data/synthetic/detection_results_shift.csv` (360 scored observations).
  - `data/synthetic/detection_summary.txt`.
  - `data/synthetic/threshold_plot_stable.png` and `threshold_plot_shift.png`.
- **Verified Quantitative Findings:**
  - Under stable conditions ($p_0$ unchanged), fixed-threshold monitoring ($T = 0.15$) fired **96 false alerts** across 360 observations (**26.67% false alert rate**).
  - Laboratories with higher intrinsic baseline resistance ($p_{0,i} \ge 0.14$) were perpetually flagged with false alarms, while low-volume laboratories generated noisy spike alerts.
  - Under shift conditions ($t \ge 24$), 150 alerts fired (**41.67% alert rate**).
  - Fixed-threshold detection exhibits zero memory: it fails to accumulate weak persistent signals and cannot adjust to facility-specific context.
- **Status:** **FROZEN**.

---

### Milestone 3: Laboratory-Specific Binomial CUSUM & Evaluation Engine
- **Core Research Question:** Does laboratory-specific sequential binomial CUSUM suppress false alarms during stable periods while detecting small sustained shifts with minimal delay?
- **Primary Source Code:** [`src/detector_cusum.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/detector_cusum.py), [`src/evaluator.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/evaluator.py), [`experiments/run_cusum_comparison.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_cusum_comparison.py), [`experiments/run_evaluation.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_evaluation.py).
- **Primary Output Artifacts:**
  - `data/synthetic/cusum_detection_results_stable.csv` and `cusum_detection_results_shift.csv`.
  - `data/synthetic/comparison_results.csv` and `comparison_summary.txt`.
  - `data/synthetic/evaluation_results.csv` (11 evaluated scenario runs, 23 metrics).
  - `data/synthetic/evaluation_summary.txt`.
  - `data/synthetic/comparison_plot.png` and `evaluation_plot.png`.
- **Verified Quantitative Findings:**
  - **Zero Stable False Alarms:** CUSUM achieved **0 false alerts** (0.00% false alarm rate) on the clean stable dataset, compared to 26.67% for fixed threshold.
  - **High Shift Sensitivity:** CUSUM detected the $\delta = +0.15$ shift across **10 / 10 laboratories (100% sensitivity)**.
  - **Rapid Detection:** Mean detection delay was **1.2 months** post-shift onset ($t = 24$), with cumulative log-likelihood scores crossing threshold $h = 4.0$ by month 25–26.
  - **Mathematical Formulation:**
    $$S_t = \max\left(0, S_{t-1} + \ln \frac{P(r_t \mid n_t, p_1)}{P(r_t \mid n_t, p_0)}\right), \quad S_0 = 0$$
    where $p_1 = \min(1.0, p_0 + \delta)$, $h = 4.0$, $\delta = 0.05$.
- **Status:** **FROZEN**.

---

### Milestone 4: Synthetic Stress Testing Framework
- **Core Research Question:** Where do sequential CUSUM algorithms break down when subjected to real-world data degradations (contaminated baselines, gradual ramps, sample size drops, systematic missingness)?
- **Primary Source Code:** [`src/stress_scenarios.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/stress_scenarios.py), [`experiments/run_stress_testing.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_stress_testing.py).
- **Primary Output Artifacts:**
  - `data/synthetic/stress_test_calibration.csv` (Contamination levels 0.0 to 0.30).
  - `data/synthetic/stress_test_gradual.csv` (Ramp durations 3, 6, 9, 12 months).
  - `data/synthetic/stress_test_sample_size.csv` (Mean monthly volume $N \in [10, 200]$).
  - `data/synthetic/stress_test_systematic_missing.csv` (MCAR, volume-dependent, resistance-correlated, temporal outages).
  - `data/synthetic/stress_test_delta_sensitivity.csv` (Tuning parameter $\delta \in [0.01, 0.20]$).
  - `data/synthetic/robustness_summary.txt`.
  - 5 diagnostic stress plots: `stress_plot_*.png`.
- **Verified Quantitative Findings:**
  - **Calibration Vulnerability:** Contaminating the 12-month calibration period ($t \in [0, 11]$) with elevated resistance inflated $\hat{p}_0$. At 20% contamination, shift sensitivity plummeted from 100% to **30.0%**, and detection delay increased from 1.2 to **7.8 months**.
  - **Volume Sensitivity:** Below $N = 30$ isolates/month, log-likelihood ratios provide weak evidence per month, increasing detection delay from 1.0 month ($N = 150$) to **4.8 months** ($N = 15$).
  - **Gradual Shifts:** Linear ramps extending over 12 months delay alert firing until month 5–6 of the ramp.
  - **Missingness Impact:** Resistance-correlated missingness (unreported positive isolates) biased $\hat{p}_0$ downward and masked true outbreaks.
- **Status:** **FROZEN**.

---

### Milestone 5: Baseline Integrity and Calibration Engine
- **Core Research Question:** Can automated statistical screening of baseline calibration data (trend assessment, changepoint detection, volume sufficiency) protect CUSUM detectors against contaminated baselines?
- **Primary Source Code:** [`src/baseline_integrity.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/baseline_integrity.py), [`src/baseline_estimator.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/baseline_estimator.py), [`experiments/run_baseline_validation.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_baseline_validation.py), [`experiments/run_contamination_sensitivity.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_contamination_sensitivity.py).
- **Primary Output Artifacts:**
  - `experiments/results/baseline_validation_summary.csv` (35 experimental runs, 9 metrics).
  - `experiments/results/baseline_acceptance_summary.csv` (Summary across 7 scenarios × 5 seeds).
  - `experiments/results/baseline_estimation_summary.csv`.
  - `experiments/results/baseline_cusum_impact.csv`.
  - `experiments/results/contamination_sensitivity_grid.csv` (6 contamination levels $\times$ 5 seeds).
  - `experiments/results/baseline_integrity_report.txt`.
  - `experiments/results/baseline_validation_plot.png` and `contamination_sensitivity_plot.png`.
- **Verified Quantitative Findings:**
  - **Screening Performance:**
    - Clean Stable baselines: **98.0% acceptance rate** (49/50 baselines accepted, 1 flagged for review, 0 rejected).
    - Abrupt Contamination: **100.0% review/rejection rate** (50/50 flagged; likelihood-ratio changepoint test detected the shift).
    - Gradual Contamination: **98.0% review/rejection rate** (49/50 flagged; binomial logistic trend test detected slope).
    - Short History ($< 6$ months): **100.0% rejection rate** (insufficient data).
    - Low Volume ($N < 100$ total isolates): **30.0% review rate** (flagged for wide confidence intervals).
    - Missing Data ($> 25\%$ missing months): **32.0% rejection rate**.
- **Status:** **FROZEN**.

---

### Milestone 5.1: Scientific and Statistical Audit of Baseline Integrity
- **Core Research Question:** Are the p-values, likelihood ratios, Fisher information matrices, and Wilson score intervals in the Baseline Integrity Engine mathematically sound and free from multiple-testing inflation?
- **Primary Source Code:** [`tests/test_audit_milestone_5_1.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/tests/test_audit_milestone_5_1.py).
- **Primary Output Artifacts:**
  - `experiments/results/milestone_5_1_audit_report.md` (17,429 bytes).
  - Handover and audit summaries.
- **Verified Quantitative Findings:**
  - **Multiple Testing Correction Verified:** `ChangePointAssessor` tests multiple candidate split points ($t \in [2, T-2]$). Confirmed that p-values are adjusted using Davies / approximate supremum distribution corrections rather than unadjusted raw likelihood-ratio p-values.
  - **Analytical Fisher Information Verified:** `TrendAssessor` computes standard errors using exact analytical Fisher information from the logistic likelihood rather than numerical differentiation.
  - **Wilson Score Interval Verified:** Hand-checked interval for $x=10, n=100 \implies [0.0552, 0.1744]$ matches analytical formula.
  - **Strict vs. Override Enforcement:** Confirmed that Strategy C (`integrity_gated_cusum`) strictly prohibits monitoring upon rejection, while Strategy D (`review_override_cusum`) incorporates documented override mechanisms.
- **Status:** **FROZEN**.

---

### Milestone 6: Integrated Research Evaluation Framework
- **Core Research Question:** Does an integrity-gated CUSUM architecture outperform unscreened CUSUM and fixed-threshold alerting across a comprehensive 450-run simulation experiment?
- **Primary Source Code:** [`src/integrated_evaluator.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/integrated_evaluator.py), [`src/integrated_pipeline.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/integrated_pipeline.py), [`experiments/run_integrated_evaluation.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_integrated_evaluation.py).
- **Primary Output Artifacts:**
  - `experiments/results/milestone_6/integrated_run_metadata.json` (15 scenarios, 30 evaluation seeds: 3000–3029, 4 strategies, 36 months, 10 labs).
  - `experiments/results/milestone_6/seed_level_results.csv` (1,800 evaluated runs, 265,119 bytes).
  - `experiments/results/milestone_6/scenario_summary.csv` (60 scenario-strategy pairs, 13 metrics).
  - `experiments/results/milestone_6/paired_strategy_comparison.csv` (Paired seed-level differences).
  - `experiments/results/milestone_6/baseline_performance.csv`, `detection_performance.csv`, `coverage_performance.csv`, `operational_performance.csv`.
  - `experiments/results/milestone_6/plot_1_*.png` through `plot_10_*.png` (10 publication plots).
  - `experiments/results/milestone_6/integrated_evaluation_report.md` (12,496 bytes).
- **Verified Quantitative Findings:**
  - **Scale:** Exactly **450 paired dataset runs** (15 scenarios $\times$ 30 seeds $\times$ 10 labs $\times$ 36 months = 162,000 observations evaluated across 4 strategies = 648,000 evaluations).
  - **The 4 Evaluated Strategies:**
    - Strategy A: Fixed-Threshold ($T = 0.15$).
    - Strategy B: Unscreened CUSUM ($h = 4.0, \delta = 0.05$).
    - Strategy C: Integrity-Gated CUSUM (CUSUM enabled only if baseline accepted).
    - Strategy D: Review-Override CUSUM (CUSUM enabled for accepted + expert-reviewed baselines).
  - **Performance Comparison:**
    - **Stable False Alert Rate:** Fixed threshold averaged **17.2% to 34.6%** false alarms per observation. CUSUM strategies achieved **0.000%** false alarms (0.019% in heterogeneous baselines).
    - **Shift Sensitivity:** Under standard abrupt shift (Scenario 2), Strategy B and D achieved **100.0% sensitivity** (mean delay: 0.25 months). Strategy C achieved **94.7% overall sensitivity** (monitoring 94.7% of labs, with 100% conditional sensitivity on monitored labs).
    - **Calibration Contamination Defense (Scenario 6):** Strategy C achieved **0.00% false alarms** by correctly gating out 100% of contaminated baselines (0.0% coverage). Strategy B monitored without warning, suffering masked detection.
    - **Insufficient History (Scenario 13):** All CUSUM strategies refused to monitor (0.0% coverage), whereas Fixed Threshold monitored blindly with 17.9% false alarms.
- **Status:** **FROZEN**.

---

### Milestone 6 Scientific Audit
- **Core Research Question:** Are the 95% confidence intervals in Milestone 6 computed using independent simulation seeds as the uncertainty unit, and is ground-truth strictly isolated?
- **Primary Source Code:** [`experiments/results/milestone_6/milestone_6_scientific_audit.md`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_6/milestone_6_scientific_audit.md).
- **Verified Quantitative Findings:**
  - Confirmed independent seeds ($n = 30$) serve as the unit of variation for all reported confidence intervals.
  - Confirmed paired evaluation: each seed $\times$ scenario combination was evaluated across all 4 strategies on the identical generated dataset.
  - Confirmed ground-truth fields (`p_baseline`, `change_point`, `delta`) are inaccessible to all detector implementations.
  - Formally qualified finite-sample zero false alarm reporting.
- **Status:** **FROZEN**.

---

### Milestone 7.1: Real-World AMR Dataset Feasibility Assessment
- **Core Research Question:** Can public AMR surveillance repositories support laboratory-specific CUSUM change detection?
- **Primary Source Code:** [`experiments/results/milestone_7/dataset_feasibility_report.md`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_7/dataset_feasibility_report.md).
- **Verified Quantitative Findings:**
  - Evaluated 5 public/semi-public sources: NCBI Pathogen Detection AST, ATLAS (Pfizer), ResistanceMap (CDDEP), ECDC / GLASS, and WHONET hospital LIS exports.
  - Feasibility verdict: Public sequence repositories (NCBI) are viable for isolate-level phenotypic distributions and geographic mapping, but **unsuitable for facility-level CUSUM** due to absent hospital laboratory identifiers.
  - WHONET-standardized exports identified as the sole clinical standard satisfying laboratory-specific CUSUM requirements (`LAB_CODE`, specimen dates, non-selected denominators).
- **Status:** **FROZEN**.

---

### Milestone 7.2: NCBI BioSample Metadata Recovery Engine
- **Core Research Question:** Can programmatic metadata recovery from NCBI BioSample, BioProject, and SRA records resolve verified diagnostic testing laboratories for the 7,219 Meropenem AST records?
- **Primary Source Code:** [`experiments/run_ncbi_metadata_recovery.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_ncbi_metadata_recovery.py), [`tests/test_ncbi_metadata_recovery.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/tests/test_ncbi_metadata_recovery.py).
- **Primary Output Artifacts:**
  - `data/external/ncbi/raw/asts (2).csv` (7,219 rows, 18 columns, SHA-256: `b48a04ad96cc97f0...`).
  - `data/external/ncbi/processed/asts_metadata_enriched.csv` (7,219 rows, 43 columns, SHA-256: `5de724382a671add...`).
  - `data/external/ncbi/processed/ncbi_retrieval_summary.json`.
  - `experiments/results/milestone_7/ncbi_metadata_recovery_report.md`.
  - `experiments/results/milestone_7/milestone_7_2_completion_note.md`.
- **Verified Quantitative Findings:**
  - **Accession Retrieval:** Exactly 7,218 unique `#BioSample` accessions requested, 7,218 returned and matched (**100.00% retrieval coverage**). 0 missing, 0 unexpected.
  - **Deterministic Cache Integrity:** SHA-256 accession hashing (`batch_<hash>.xml`) validated across 49 batches (batch size 150).
  - **Row & Column Preservation:** Exactly 7,219 rows and 18 original columns preserved without alteration (0 cell mismatches).
  - **Laboratory Provenance Finding:** **0 records (0.00%) possess a verified AST-testing laboratory identifier**. 100% document proxy institutions (`submitting_organization`, `collected_by`).
  - **Date Precision Limitation:** **53.79% (3,883 records)** provide only year precision (`YYYY`), **42.26% (3,051 records)** provide day precision (`DAY`), and **3.95% (285 records)** provide year-month precision (`YEAR_MONTH`).
  - **Decisions:** Isolate AST: **GO**; Geographic: **GO**; Temporal: **CONDITIONAL GO**; Laboratory CUSUM: **NO-GO**.
- **Status:** **FROZEN**.

---

### Milestone 7.3: Descriptive External AST Dataset Analysis
- **Core Research Question:** What are the empirical phenotypic resistance proportions, quantitative MIC distributions, and geographic/temporal trajectories of the enriched NCBI Meropenem AST dataset?
- **Primary Source Code:** [`src/external_ast_analysis.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/src/external_ast_analysis.py), [`experiments/run_milestone_7_3_analysis.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_milestone_7_3_analysis.py), [`tests/test_external_ast_analysis.py`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/tests/test_external_ast_analysis.py).
- **Primary Output Artifacts:**
  - 10 structured CSV exports (`dataset_profile_summary.csv`, `phenotypic_resistance_by_standard.csv`, `quantitative_mic_distributions.csv`, `geographic_resistance_country.csv`, `temporal_annual_trends.csv`, etc.).
  - 5 publication-quality figures: `fig1`–`fig5` (PNG, 300 DPI).
  - `experiments/results/milestone_7/milestone_7_3/milestone_7_3_analysis_summary.json`.
  - `experiments/results/milestone_7/milestone_7_3/milestone_7_3_external_ast_analysis_report.md`.
- **Verified Quantitative Findings:**
  - **Cohort Size:** 7,219 records; 100% *Escherichia coli* tested against Meropenem.
  - **Phenotypes:** Susceptible: 6,404 (88.71%), Intermediate: 16 (0.22%), Resistant: 76 (1.05%), Not Defined: 723 (10.02%).
  - **Interpretable Resistance Rate:** **1.17%** ($76 / 6,496$, 95% Wilson CI: **[0.94%, 1.46%]**).
  - **Non-Susceptible Rate:** **1.42%** ($92 / 6,496$, 95% Wilson CI: **[1.16%, 1.73%]**).
  - **Testing Standards:**
    - CLSI ($n = 5,812$): 5,767 S, 8 I, 37 R, 0 ND $\to$ **0.64% resistance** [0.46%, 0.88%].
    - EUCAST ($n = 1,373$): 635 S, 8 I, 37 R, 693 ND $\to$ **5.44% resistance** [3.97%, 7.41%].
  - **Quantitative Susceptibility:** 7,205 broth microdilution MICs (median: 0.0625 mg/L; 98.61% $\le 1.0$ mg/L) and 14 disk diffusion measurements (median: 28.5 mm).
  - **Geographic Concentration:** 26 countries; United States accounts for 78.17% ($n = 5,643$).
  - **Temporal Span:** 16 years (2009–2025); 3,336 records eligible for monthly series across 85 distinct calendar months.
  - **Dual-Testing Case Study:** Single isolate `SAMN03892121` (`PDT000077415.3`) exhibited borderline discordance: BD Disk 15.0 mm (Resistant under CLSI) vs. Vitek MIC 2.0 mg/L (Intermediate under CLSI).
- **Status:** **FROZEN**.

---

### Milestone 7.3: Scientific Validation Audit
- **Core Research Question:** Are the epidemiological inferences, denominator definitions, standard comparisons, and quantitative distributions in Milestone 7.3 scientifically sound and reproducible?
- **Primary Source Code:** [`experiments/results/milestone_7/milestone_7_3/milestone_7_3_scientific_audit.md`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_7/milestone_7_3/milestone_7_3_scientific_audit.md).
- **Verified Quantitative Findings:**
  - Confirmed 100% of phenotype classifications originate from submitter depositions; zero phenotypes were inferred or recalculated.
  - Confirmed that EUCAST's higher resistance rate (5.44% vs. 0.64%) is an artifact of selective submitter reporting (50.5% uninterpreted wild-type isolates).
  - Confirmed 14 disk diffusion records are statistically negligible and support no generalized performance claims.
  - Added 4 automated unit tests (Tests 13–16 in `tests/test_external_ast_analysis.py`).
  - Total test suite expanded to **269 passing tests**.
- **Status:** **FROZEN**.

---

## 3. Systematic Evidence Classification Table

| # | Artifact Identifier | Repository Path | Milestone | Evidence Type | Primary Research Question Addressed | Main Empirical Findings | Limitations | Status |
|---|---|---|:---:|:---:|---|---|---|:---:|
| 1 | Synthetic Surveillance Data | `data/synthetic/observations_*.csv` | M1 | Synthetic Exp. | Can synthetic generators emulate heterogeneous AMR testing streams? | Beta-distributed baselines ($p_0 \sim 0.09$), Poisson volume ($N \sim 100$), step shift at month 24 ($\delta = +0.15$). | Synthetic distribution; lacks biological clonal clustering. | **Frozen** |
| 2 | Fixed-Threshold Alert Log | `data/synthetic/detection_results_*.csv` | M2 | Synthetic Exp. | What is the false alarm and sensitivity profile of fixed-threshold alerting? | High false alarm rate (26.67% on stable data); zero temporal memory; cannot adapt to lab baselines. | Evaluated only on synthetic cohort. | **Frozen** |
| 3 | Binomial CUSUM Log | `data/synthetic/cusum_detection_results_*.csv` | M3 | Synthetic Exp. | Does laboratory-specific CUSUM eliminate false alarms while detecting shifts? | 0 false alarms on clean stable series; 100% shift sensitivity; 1.2 month mean detection delay. | Requires known $p_{0,i}$ or clean calibration window. | **Frozen** |
| 4 | Synthetic Stress Test Grid | `data/synthetic/stress_test_*.csv` | M4 | Synthetic Exp. | Where do sequential CUSUM algorithms break down under data degradation? | Contaminated baselines inflate $\hat{p}_0$ (sensitivity drops to 30%); low volume ($N < 30$) delays alerts. | Synthetic perturbation scenarios. | **Frozen** |
| 5 | Baseline Validation Summary | `experiments/results/baseline_validation_summary.csv` | M5 | Methodological | Can statistical screening protect CUSUM detectors against contaminated baselines? | 98% clean baselines accepted; 98–100% contaminated baselines flagged for review/rejection. | Fixed 12-month calibration window assumed. | **Frozen** |
| 6 | Baseline Audit Report | `experiments/results/milestone_5_1_audit_report.md` | M5.1 | Scientific Audit | Are p-values, likelihood ratios, and Wilson score intervals mathematically sound? | Davies multiple-testing correction verified; analytical Fisher information verified; strict mode confirmed. | Theoretical and unit test audit. | **Frozen** |
| 7 | Integrated 450-Run Dataset | `experiments/results/milestone_6/seed_level_results.csv` | M6 | Synthetic Exp. | Does integrity-gated CUSUM outperform fixed thresholds across 450 paired runs? | Strategy C/D eliminate false alarms (0.00%) and protect against contaminated calibration (0% false coverage). | Synthetic multi-scenario simulation. | **Frozen** |
| 8 | Scenario Summary Metrics | `experiments/results/milestone_6/scenario_summary.csv` | M6 | Synthetic Exp. | What are the quantitative performance differences across 15 stress scenarios? | Fixed threshold FAR 17.2%–34.6%; CUSUM FAR 0.00%; Strategy C gates out 100% of contaminated baselines. | Evaluated across 30 Monte Carlo seeds. | **Frozen** |
| 9 | Integrated Evaluation Report | `experiments/results/milestone_6/integrated_evaluation_report.md` | M6 | Synthetic Exp. | Synthesis of 4-strategy integrated evaluation framework. | Established superiority of baseline integrity screening combined with binomial CUSUM. | Simulation benchmarks only. | **Frozen** |
| 10 | Integrated Audit Report | `experiments/results/milestone_6/milestone_6_scientific_audit.md` | M6.0 | Scientific Audit | Do 95% CIs use independent evaluation seeds as uncertainty units? | 30 independent seeds verified as uncertainty unit; paired evaluation confirmed; zero ground-truth leakage. | Audit of simulation mechanics. | **Frozen** |
| 11 | Real-World Feasibility Report | `experiments/results/milestone_7/dataset_feasibility_report.md` | M7.1 | Observational Feas | Can public AMR repositories support facility-level CUSUM early-warning? | NCBI AST lacks facility IDs; WHONET hospital LIS exports identified as true real-world gold standard. | Qualitative and schema survey. | **Frozen** |
| 12 | Raw NCBI AST Export | `data/external/ncbi/raw/asts (2).csv` | M7.2 | External Obs. | Baseline input dataset for real-world Meropenem AST feasibility. | 7,219 records, 18 columns, 100% Meropenem testing against *E. coli*. SHA-256 verified. | Unselected submission bias; missing lab IDs. | **Frozen** |
| 13 | Enriched NCBI AST Dataset | `data/external/ncbi/processed/asts_metadata_enriched.csv` | M7.2 | External Obs. | Enriched dataset linking BioSample, SRA, and geographical provenance. | 7,219 rows, 43 columns; 7,218 unique BioSamples matched (100%); 0 verified testing facilities. | 53.8% year-only date precision. | **Frozen** |
| 14 | Metadata Recovery Summary | `data/external/ncbi/processed/ncbi_retrieval_summary.json` | M7.2 | Observational Rec | Machine-readable retrieval metrics and provenance breakdown. | 100% BioSample retrieval; 100% date concordance; 0% verified AST laboratories (100% proxy). | Reflects public NCBI attributes only. | **Frozen** |
| 15 | Metadata Recovery Report | `experiments/results/milestone_7/ncbi_metadata_recovery_report.md` | M7.2 | Observational Rec | Synthesis of BioSample metadata recovery and facility feasibility. | Declared NO-GO for laboratory-level CUSUM; GO for isolate AST and regional geography. | Empirical database audit. | **Frozen** |
| 16 | Milestone 7.2 Completion Note | `experiments/results/milestone_7/milestone_7_2_completion_note.md` | M7.2 | Methodological | Formal acceptance and cryptographic record of recovery engine. | All 18 raw columns preserved (0 mismatches); duplicate isolate preserved; hash-based caching locked. | Administrative handover. | **Frozen** |
| 17 | Descriptive Analysis Summary | `experiments/results/milestone_7/milestone_7_3/milestone_7_3_analysis_summary.json` | M7.3 | Observational Stat | Machine-readable quantitative, phenotypic, and temporal metrics. | Interpretable resistance 1.17% [0.94%, 1.46%]; CLSI (0.64%) vs EUCAST (5.44%); 7,205 MICs; 26 countries. | External submitted data only. | **Frozen** |
| 18 | External AST Research Report | `experiments/results/milestone_7/milestone_7_3/milestone_7_3_external_ast_analysis_report.md` | M7.3 | Observational Stat | Comprehensive epidemiological and susceptibility characterization. | Validated phenotypic, quantitative, geographic, and temporal distributions; dual-testing case study. | Submitted sequence-linked cohort. | **Frozen** |
| 19 | Milestone 7.3 Scientific Audit | `experiments/results/milestone_7/milestone_7_3/milestone_7_3_scientific_audit.md` | M7.3 | Scientific Audit | Independent scientific validation of descriptive AST pipeline. | Confirmed 100% source-reported phenotypes; explained EUCAST reporting artifact; verified 269 tests. | Audit of descriptive analysis. | **Frozen** |
| 20 | Complete Test Suite | `tests/test_*.py` (12 test modules) | M1–M7 | Methodological | Automated unit and integration test harness. | Exactly 269 passing tests verifying mathematics, schemas, detectors, and pipelines. | Code regression suite. | **Editable** |

---

## 4. Verified Quantitative Findings Summary

All figures below have been verified directly against primary data files in the workspace:

```
+----------------------------------------------------------------------------------------------------+
| SUMMARY OF VERIFIED QUANTITATIVE FINDINGS                                                          |
+-------------------------------------------------+-----------------------------------+--------------+
| Metric Description                              | Verified Empirical Value          | Source File  |
+-------------------------------------------------+-----------------------------------+--------------+
| Synthetic Cohort Size (M1/M2/M3)                | 10 laboratories × 36 months = 360 | obs_*.csv    |
| Synthetic Simulation Scope (M6)                 | 15 scenarios × 30 seeds = 450     | m6_meta.json |
| Total Strategy Evaluations (M6)                 | 450 runs × 4 strategies = 1,800   | seed_res.csv |
| Total Observations Evaluated in M6 Experiment   | 1,800 × 360 obs = 648,000         | seed_res.csv |
| Fixed Threshold False Alarm Rate (M6 Scenario 1)| 17.42% of scored observations     | scen_sum.csv |
| CUSUM False Alarm Rate (M6 Scenario 1)          | 0.000% of scored observations     | scen_sum.csv |
| Strategy C Contamination Defense (M6 Scenario 6)| 0.00% coverage (100% rejected)    | scen_sum.csv |
| Clean Stable Baseline Acceptance Rate (M5)      | 98.00% (49 / 50 baselines)        | base_acc.csv |
| Contaminated Baseline Flag Rate (M5)            | 98.0%–100.0% flagged for review   | base_acc.csv |
| Total NCBI Real-World AST Records (M7)          | Exactly 7,219 records             | asts_enr.csv |
| Unique NCBI BioSample Accessions Queried (M7.2) | Exactly 7,218 accessions          | ret_sum.json |
| BioSample Metadata Retrieval Match Rate (M7.2)  | Exactly 7,218 / 7,218 (100.00%)   | ret_sum.json |
| Verified AST-Testing Laboratory Identifiers (M7)| Exactly 0 / 7,219 (0.00%)         | asts_enr.csv |
| Meropenem Susceptible Records (M7.3)            | Exactly 6,404 records (88.71%)    | m7_3_sum.csv |
| Meropenem Resistant Records (M7.3)              | Exactly 76 records (1.05%)        | m7_3_sum.csv |
| Meropenem Intermediate Records (M7.3)           | Exactly 16 records (0.22%)        | m7_3_sum.csv |
| Meropenem 'Not Defined' Records (M7.3)          | Exactly 723 records (10.02%)      | m7_3_sum.csv |
| Interpretable Phenotype Denominator (M7.3)      | Exactly 6,496 records (89.98%)    | m7_3_sum.csv |
| Overall Observed Resistance Rate (M7.3)         | 1.1700% [95% CI: 0.9351%–1.4633%] | m7_3_sum.csv |
| CLSI Interpretable Resistance Rate (M7.3)       | 0.6366% [95% CI: 0.4578%–0.8847%] | by_std.csv   |
| EUCAST Interpretable Resistance Rate (M7.3)     | 5.4412% [95% CI: 3.9658%–7.4262%] | by_std.csv   |
| Quantitative Broth Microdilution MIC Records    | Exactly 7,205 records (99.81%)    | mic_dist.csv |
| Quantitative Agar Disk Diffusion Records        | Exactly 14 records (0.19%)        | disk_dist.csv|
| Records with Only Year Precision (YYYY) (M7.2)  | Exactly 3,883 records (53.79%)    | ret_sum.json |
| Monthly-Eligible Records (DAY + YYYY-MM) (M7.3)  | Exactly 3,336 records (46.21%)    | mon_trnd.csv |
| Distinct Countries Represented (M7.3)           | Exactly 26 countries (USA: 78.17%)| geo_cntry.csv|
| Current Project Automated Unit/Integration Tests| Exactly 269 tests (100% passing)  | pytest logs  |
+-------------------------------------------------+-----------------------------------+--------------+
```

---

## 5. Explicit Evidence Boundaries

A foundational requirement of the AMR Sentinel research program is to strictly delineate what the evidence supports from what it does not:

```
+----------------------------------------------------------------------------------------------------+
| EVIDENTIAL BOUNDARY MATRIX                                                                         |
+----------------------------------+----------------------------------+------------------------------+
| TIER A: Demonstrated Synthetic   | TIER B: Observed Real-World      | TIER C: Undemonstrated       |
| Experimental Evidence            | External Evidence (NCBI)         | Clinical Hypotheses          |
+----------------------------------+----------------------------------+------------------------------+
| 1. Laboratory-specific binomial  | 1. Quantitative Meropenem MIC    | 1. Real-world hospital CUSUM |
|    CUSUM eliminates stable false |    distribution for 7,205 E. coli|    alert performance on live |
|    alarms (0.00% vs 26.7%).      |    isolates (median 0.0625 mg/L).|    electronic health records.|
|                                  |                                  |                              |
| 2. Likelihood-ratio changepoint  | 2. Phenotypic resistance rate of | 2. Clinical early-warning    |
|    and logistic trend screening  |    1.17% [0.94%–1.46%] among     |    detection delay under     |
|    flags 98%–100% of contaminated|    interpretable submissions.    |    routine hospital workflow.|
|    baselines.                    |                                  |                              |
|                                  | 3. High concentration of public  | 3. Feasibility of automated  |
| 3. Strategy C gating completely  |    submissions in the US (78.2%) |    baseline calibration from |
|    protects detectors against    |    and selective reporting in    |    public genomic databases. |
|    masked detection.             |    EUCAST phenotypes (50.5% ND). |                              |
|                                  |                                  | 4. Population-level true AMR |
| 4. Monte Carlo evaluation on     | 4. Presence of borderline method |    prevalence across general |
|    450 paired runs confirms      |    discordance (Disk 15mm R vs   |    unselected patient cohorts|
|    superiority across 15 stress  |    Vitek 2.0mg/L I).             |    from NCBI submissions.    |
|    scenarios.                    |                                  |                              |
+----------------------------------+----------------------------------+------------------------------+
```

### Clarification on What Has NOT Been Demonstrated:
1. **No Facility-Level CUSUM on Real Data:** Because 0.00% of NCBI records identify the clinical diagnostic testing laboratory, CUSUM has **not** been run on real-world facilities.
2. **No Routine Clinical Validation:** Synthetic experiments prove mathematical robustness under controlled distributional models; they do not prove that hospital infection control teams will find CUSUM thresholds operationally actionable without LIS integration.

---

## 6. Identified Research Limitations, Missing Evidence & Unresolved Questions

### Limitations of Current Work:
1. **Public Sequence Selection Bias:** Isolates submitted to NCBI Pathogen Detection are heavily enriched for outbreak investigations, carbapenemase genomic studies, and specialized research cohorts. They do not represent unselected consecutive clinical specimens.
2. **Temporal Sparsity in Real Data:** Over 53% of NCBI records lack month-level precision, preventing continuous time-series modeling.
3. **Synthetic Generative Assumptions:** The synthetic generator models independent binomial trials conditional on $p_{0,i}$ and Poisson volume. Real clinical testing exhibits intra-hospital clonal clustering, ward-specific outbreaks, and non-Poisson repeat sampling.

### Missing Evidence:
1. **Facility-Identified Real Surveillance Data:** Electronic laboratory information system (LIS) extracts containing anonymized `LAB_CODE`, specimen collection timestamps, and daily isolate counts (e.g., WHONET exports).
2. **Multi-Organism / Multi-Drug Scope:** Milestones 1–6 modeled generic single-organism/single-drug surveillance; Milestone 7 evaluated Meropenem in *E. coli*. Co-resistance and multi-drug panels have not been evaluated.
3. **Clinical Threshold Actionability:** Optimal setting of CUSUM control limit $h$ relative to hospital size, bed capacity, and epidemiological response protocols.

### Unresolved Research Questions for Milestone 8.2+:
1. How should the literature review contextualize the gap between theoretical CUSUM models (Milestones 1–6) and the data reality of global AMR repositories (Milestone 7)?
2. What specific architectural and data requirements must be specified for a production-grade LIS ingestion adapter in Milestone 8?
3. How can WHONET export standards be integrated into AMR Sentinel's schema to bridge the gap between synthetic validation and clinical deployment?

---

## 7. Recommended Inputs for Milestone 8.2

Based on this inventory, Milestone 8.2 (Literature Review & Problem Formulation Synthesis) should ingest:
1. **Statistical Framework:** The binomial sequential CUSUM formulation and likelihood-ratio baseline screening algorithms validated in Milestones 3, 5, and 5.1.
2. **Simulation Benchmarks:** The 15-scenario comparative findings and paired seed results from Milestone 6 (`experiments/results/milestone_6/scenario_summary.csv`).
3. **Data Reality Benchmark:** The empirical findings of Milestone 7.2 and 7.3, specifically the 0.00% laboratory identification rate and the selective reporting bias documented in [`milestone_7_3_scientific_audit.md`](file:///C:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_7/milestone_7_3/milestone_7_3_scientific_audit.md).
4. **WHONET Integration Requirement:** The specification derived from Milestone 7.1 that clinical LIS data remains the required input for real-world surveillance deployment.

