# AMR Sentinel — Milestone 8.5
## Research Positioning Statement: Problem Formulation, Hypotheses, and Scientific Boundaries

**Document:** `experiments/results/milestone_8/research_positioning_statement.md`  
**Milestone:** 8.5  
**Date:** November 2026  
**Status:** Completed  
**Referenced Deliverables:**
- Literature Review: [`literature_review.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/literature_review.md)
- Problem Formulation: [`research_problem_formulation.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/research_problem_formulation.md)
- Gap Analysis: [`research_gap_analysis.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/research_gap_analysis.md)
- Contribution Matrix: [`contribution_validation_matrix.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/contribution_validation_matrix.csv)

---

## 1. Central Research Statement

> **Working Research Statement:**  
> *AMR Sentinel evaluates a baseline-integrity-gated, laboratory-specific sequential monitoring framework for antimicrobial resistance, emphasizing the fundamental trade-off between detection performance, calibration reliability, and operational surveillance coverage.*

This statement is deliberately formulated as an **evaluative and operational framework investigation**, rather than an unverified claim of de novo mathematical discovery. It captures the core design philosophy: in real-world clinical and public health microbiology, sequential change detection cannot be safely evaluated or deployed without explicit mechanisms to assess whether historical baselines are fit for calibration.

---

## 2. Central Research Problem

In hospital networks and regional diagnostic systems, antimicrobial resistance (AMR) proportions exhibit marked inter-facility heterogeneity due to differences in clinical specialty mix, patient acuity, local empiric prescribing practices, and referral pathways.

Traditional surveillance systems rely either on **static fixed thresholds** (e.g., universal 20% or 30% resistance ceilings) or retrospective annual aggregations (e.g., WHO GLASS, EARS-Net). Under baseline heterogeneity:
1. Fixed thresholds saturate in high-prevalence units with continuous false alarms (up to 100% alarm rates or 34.62% observation-level false alert rates in Scenario 12), inducing severe alert fatigue.
2. Fixed thresholds remain completely blind to clinically significant emergence events in low-prevalence units where resistance surges but stays beneath the arbitrary static threshold.
3. Annual reporting introduces a 12-to-24-month operational latency that precludes rapid infection-control intervention.

Sequential change detection schemes, specifically **binomial Cumulative Sum (CUSUM)** control charts parameterized to facility-specific in-control proportions ($p_{0,\ell}$), offer a mathematically grounded approach to tracking local deviations. However, sequential surveillance algorithms face three practical failure modes:
- **Baseline Contamination:** Historical calibration records ("Phase I") frequently contain unrecognized historical outbreaks, step-changes, or secular trends. Calibrating CUSUM parameters on contaminated baselines inflates $\hat{p}_0$, leading to severe signal masking and detection failure during subsequent true emergence events (sensitivity collapsing from ~100% to 46.0% or complete non-detection in stress testing).
- **Volume Volatility and Sparsity:** Monthly isolate volumes ($n_t$) fluctuate heavily, with periodic sparse months ($n_t < 10$). Models that do not condition directly on discrete binomial sample size suffer unstable variance and spurious alarms.
- **Reporting Incompleteness and Coverage Distortion:** Restricting surveillance only to clean baselines inevitably excludes non-compliant or data-poor facilities. If researchers report only *conditional sensitivity* on monitored facilities without reporting *monitoring coverage fraction*, surveillance evaluation creates a distorted impression of network-wide public health protection.

---

## 3. Primary Research Question

**Can facility-level antimicrobial resistance surveillance become more reliable and operationally viable by coupling laboratory-specific binomial sequential change detection with automated Phase I baseline integrity screening, and how does explicit baseline eligibility gating govern the trade-off between detection sensitivity, false alarm suppression, and network monitoring coverage?**

---

## 4. Testable Hypotheses

### Hypothesis 1: Superiority Over Fixed Thresholds Under Heterogeneity
*In surveillance networks exhibiting inter-laboratory baseline heterogeneity ($p_0 \in [0.05, 0.40]$), laboratory-specific binomial CUSUM ($\delta=0.10, h=8.0$) significantly reduces observation-level false alert rates ($\text{FAR}_{\text{obs}} < 0.1\%$) and false alarm episodes ($\text{FAE}_{\text{lab}} < 0.05$) compared to fixed-threshold alerting ($T=0.30$, $\text{FAR}_{\text{obs}} > 20\%$), while achieving equal or superior conditional sensitivity to true resistance shifts.*

- **Empirical Status:** **CONFIRMED in synthetic benchmark.** (Scenario 12: CUSUM achieved 100.0% conditional sensitivity with $\text{FAR}_{\text{obs}} = 0.02\%$ and 0.003 episodes/lab, whereas Fixed Thresholding exhibited 76.33% sensitivity, 34.62% $\text{FAR}_{\text{obs}}$, and 0.853 episodes/lab).

### Hypothesis 2: Mitigation of Signal Masking via Baseline Integrity Gating
*Automated Phase I baseline screening that evaluates volume sufficiency, changepoint stability (Davies-corrected binomial GLR), and trend stability (logistic regression) will intercept $\ge 90\%$ of contaminated calibration streams, preventing CUSUM initialization on inflated baselines and eliminating downstream signal masking.*

- **Empirical Status:** **CONFIRMED in synthetic benchmark.** (Scenario 6: Integrity-Gated CUSUM intercepted 100.0% of contaminated baselines with 0.0% coverage admitted to automated monitoring, whereas Unscreened CUSUM admitted 100.0% of contaminated baselines resulting in severe bias).

### Hypothesis 3: The Coverage–Sensitivity Duality
*Introducing baseline eligibility gating decreases overall network sensitivity ($S_{\text{overall}} = C \cdot S_{\text{cond}}$) relative to conditional sensitivity ($S_{\text{cond}}$) across multi-facility networks containing data-quality defects, establishing that surveillance sensitivity cannot be interpreted validly without reporting monitoring coverage fraction ($C$).*

- **Empirical Status:** **CONFIRMED in synthetic benchmark.** Across all 13 shift scenarios in Milestone 6, Integrity-Gated CUSUM achieved high conditional sensitivity ($S_{\text{cond}} = 95.87\%$) on accepted facilities, but network coverage averaged $C = 79.20\%$, yielding an overall network sensitivity of $S_{\text{overall}} = 80.38\%$ (a 15.49 percentage point gap).

### Hypothesis 4: Stability Under Observation Sparsity and Volume Overdispersion
*Formulating the CUSUM log-likelihood ratio directly on binomial count distributions with sample-size conditioning ($n_{it}$) prevents false-alarm inflation ($\text{FAR}_{\text{obs}} = 0.00\%$) during low-volume ($\mu=30$) and high-variance periods, where normal-approximation and fixed-rate charts break down.*

- **Empirical Status:** **CONFIRMED in synthetic benchmark.** (Scenarios 7 and 14: CUSUM maintained 0.00% false alarms and 87.0%–97.8% conditional sensitivity).

---

## 5. Defensible Scientific Contributions

AMR Sentinel's valid contributions fall into clear, scientifically grounded categories:

1. **Empirical Characterization of Multi-Facility Surveillance Trade-Offs (Empirical Contribution - Type C):**
   A systematic, reproducible 15-scenario synthetic evaluation benchmark (450 paired runs, 30 independent seeds, 33,000 simulated series) quantifying the exact operational trade-offs between fixed thresholds, unscreened CUSUM, gated CUSUM, and review-override CUSUM under controlled stress conditions (trends, changepoints, missingness, volume dispersion).

2. **Standardization of Coverage-Aware Surveillance Reporting (Empirical / Documentation Contribution - Type C):**
   Formal demonstration that reporting sensitivity without monitoring coverage fraction is misleading for gated surveillance systems. Establishing the reporting triad ($C$, $S_{\text{cond}}$, $S_{\text{overall}}$) alongside detection delay and false-alarm episodes as a rigorous evaluation standard.

3. **Engineering Integration of Phase I Quality Screening with Sequential Binomial CUSUM (Engineering Integration - Type B):**
   A unified, modular, open-source computational pipeline (`src/detector_cusum.py`, `src/baseline_integrity.py`) combining empirical pooled baseline estimation, Davies-corrected likelihood ratio changepoint testing, logistic trend modeling, discrete 3-state gating (`ACCEPTED`, `REVIEW`, `REJECTED`), and missing-observation resilience.

4. **Empirical Audit and Data Specification for Public AST Feasibility (Empirical / Methodological Contribution - Types C/D):**
   A record-level provenance audit of 7,219 NCBI meropenem AST records demonstrating that public sequence databases currently possess 0.00% verified testing-laboratory provenance, accompanied by a comprehensive minimum laboratory data specification defining the 19 critical fields required for future real-world validation.

---

## 6. Strict Scope Boundaries and Explicit Non-Claims

To maintain absolute documentation integrity, AMR Sentinel explicitly declares what it does **NOT** claim:

1. **NO Claim of Prospective Clinical or Epidemiological Validation:**
   AMR Sentinel has been evaluated strictly on synthetic benchmark datasets and retrospective observational metadata. It has **not** been tested in prospective clinical trials or live Laboratory Information Systems (LIS/HIS). Real-world clinical utility, physician workflow impact, and infection-control outcomes remain unproven.

2. **NO Claim that Public NCBI AST Data Validate the CUSUM Detector:**
   The 7,219 NCBI meropenem AST records analyzed in Milestone 7 do **not** validate the laboratory-specific CUSUM detector. Due to the absence of verified testing laboratory identifiers (0.00%), public NCBI AST data were used solely for cross-sectional descriptive epidemiology and data feasibility analysis.

3. **NO Claim of De Novo Mathematical Discovery in Sequential Analysis:**
   The CUSUM formulation is credited to Page (1954), the SPRT log-likelihood ratio to Wald (1947), the binomial counted CUSUM to Lucas (1982), and the Phase I/Phase II distinction to Woodall (2006). AMR Sentinel provides domain-specific adaptation, engineering integration, and empirical benchmarking, not a new statistical detector.

4. **NO Claim that Eligibility Gating "Fixes" Defective Data:**
   When a laboratory history is contaminated or insufficient, the baseline integrity gate does not magically correct or impute the data. It **refuses automated monitoring** (`REJECTED` or `REVIEW`), protecting the system against false alarms by explicitly sacrificing network coverage.

5. **NO Claim of Full Solution for Non-Ignorable Missingness (MNAR):**
   While setting the LLR increment $Z=0$ provides a mathematically sound neutral update under random missingness (MCAR), informative missingness where reporting ceases due to resistance surges (Scenario 11) is an open statistical challenge that is not fully solved by the current implementation.
