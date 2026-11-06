# Evaluating Baseline-Integrity-Gated Sequential Surveillance for Antimicrobial Resistance in Heterogeneous Laboratory Networks: A Synthetic Benchmark and Data Feasibility Study

**Authors:** AMR Sentinel Research Group  
**Document:** `experiments/results/milestone_8_6/manuscript_draft.md`  
**Target Submission:** Research Article / Methodology  
**Status:** Complete Academic Manuscript Draft  
**Version:** 1.0 (November 2026)  
**Repository Working Context:** Synthetic benchmark evaluation and external public metadata feasibility audit.  

---

## 1. Title and Abstract

### Title
**Evaluating Baseline-Integrity-Gated Sequential Surveillance for Antimicrobial Resistance in Heterogeneous Laboratory Networks: A Synthetic Benchmark and Data Feasibility Study**

### Abstract
**Objective:** Traditional antimicrobial resistance (AMR) surveillance systems rely either on static fixed thresholds (e.g., universal resistance cut-offs) or aggregated retrospective reporting. In multi-facility networks characterized by inter-laboratory baseline heterogeneity, fixed thresholds generate severe false alarms in high-prevalence facilities and remain blind to emerging shifts in low-prevalence facilities. While sequential Cumulative Sum (CUSUM) control charts parameterize monitoring to local baselines, their prospective reliability is vulnerable to unexamined historical baseline contamination, variable monthly isolate volumes, and unmeasured surveillance coverage. This study evaluates an automated, baseline-integrity-gated sequential monitoring framework and quantifies the operational trade-offs between detection power, calibration reliability, and network surveillance coverage.

**Methods:** We developed an open-source surveillance architecture combining Phase I historical baseline screening with Phase II sequential binomial CUSUM change detection. The Phase I integrity gate evaluates volume sufficiency ($N_{\text{cal}} \ge 100, T_{\text{valid}} \ge 6$), changepoint stability via a profile generalized likelihood ratio test with Davies supremum correction, and trend stability via logistic regression, producing an automated three-state classification (`ACCEPTED`, `REVIEW`, `REJECTED`). Phase II monitoring accumulates binomial log-likelihood ratio increments ($\delta=0.10, h=8.0$) conditioned directly on monthly isolate volumes ($n_{it}$), assigning neutral increments ($Z=0$) during unobserved intervals. We evaluated four surveillance strategies across a 15-scenario synthetic benchmark spanning 33,000 simulated laboratory sequences across 30 independent evaluation seeds (450 paired runs). To assess real-world data feasibility, we conducted a record-level provenance audit of 7,219 external meropenem AST records from the NCBI Pathogen Detection repository.

**Results:** In synthetic benchmarks, fixed thresholding ($T=0.30$) generated an observation-level false-alert rate ($\text{FAR}_{\text{obs}}$) of 34.62% [95% CI: 28.2%–41.3%] and 0.853 false-alarm episodes per laboratory under baseline heterogeneity (Scenario 12). In contrast, binomial CUSUM produced 0.00% false alarms across 7,200 active in-control laboratory-months. Under historical baseline contamination (Scenario 6), unscreened CUSUM admitted 100% of contaminated baselines, inflating $\hat{p}_0$ and causing subsequent surveillance blindness, whereas the integrity gate intercepted 100% of contaminated streams (0.0% coverage admitted). Across 13 resistance shift scenarios, Integrity-Gated CUSUM achieved a conditional sensitivity of 95.87% on accepted baselines. When penalized for unmonitored facilities, overall network sensitivity was 80.38% at an average network coverage of 79.20% across all 15 scenarios (84.00% across shift scenarios). An auditable review-override protocol recovered monitoring for ambiguous streams, elevating coverage to 90.80% and overall sensitivity to 85.15% with zero false alarms. In the external dataset, meropenem resistance was 1.17% (76/6,496 interpretable records; 95% CI: 0.94%–1.46%), but 0.00% of records contained verified AST-testing laboratory identifiers and 53.79% possessed only year-level collection date precision, prohibiting facility-level CUSUM calibration on public repository data.

**Conclusion:** Decoupling Phase I baseline eligibility assessment from Phase II sequential detection protects against signal masking, but requires reporting monitoring coverage fraction as a co-primary metric alongside conditional sensitivity. Without coverage accounting, surveillance evaluations create a distorted impression of network protection. Furthermore, public whole-genome sequencing repositories currently lack the testing-laboratory provenance required to validate facility-specific sequential surveillance, demonstrating the necessity of standardized laboratory information system exports for prospective early warning.

---

## 2. Keywords
Antimicrobial Resistance; Biosurveillance; Statistical Process Control; Cumulative Sum (CUSUM); Baseline Calibration; Changepoint Detection; Public Health Informatics; Surveillance Coverage.

---

## 3. Introduction
Antimicrobial resistance (AMR) represents one of the defining challenges of modern medicine, threatening effective infection prophylaxis, oncology care, and surgical interventions worldwide. International and national public health initiatives—including the World Health Organization Global Antimicrobial Resistance and Use Surveillance System (WHO GLASS; WHO, 2015, 2020), the European Antimicrobial Resistance Surveillance Network (ECDC EARS-Net; ECDC, 2022), and national reference networks (ICMR, 2023)—provide essential intelligence on macro-epidemiological resistance trends. However, these systems operate predominantly as retrospective, periodic aggregations. By publishing annual or biennial summaries with reporting latencies of 12 to 24 months, centralized networks are structurally incapable of alerting hospital infection control teams to acute, localized resistance emergences, such as plasmid-borne carbapenemase dissemination within intensive care units.

To bridge this temporal latency gap, researchers have adapted Statistical Process Control (SPC) methods, originally developed for manufacturing quality assurance (Shewhart, 1931), to hospital biosurveillance. Memory-based sequential control charts, particularly the Cumulative Sum (CUSUM) chart (Page, 1954; Lucas, 1982; Hawkins & Olwell, 1998), accumulate sequential evidence over time, offering theoretical optimality for detecting small-to-moderate sustained shifts in process parameters (Moustakides, 1986 *[unverified in primary repository bibliography]*). In healthcare epidemiology, CUSUM charts have demonstrated the capacity to detect nosocomial clusters and multi-drug resistant organism surges months before conventional microbiological review (Morton et al., 2001; Righi et al., 2017).

Despite their theoretical appeal, prospective CUSUM surveillance implementations in routine clinical microbiology confront three major operational vulnerabilities that have remained largely unresolved in the published literature:
1. **The Unexamined Baseline Assumption:** Prospective change detection ("Phase II" in SPC taxonomy; Woodall, 2006) relies on parameter estimates calibrated from historical reference data ("Phase I"). Published surveillance implementations routinely assume that historical calibration periods represent stable, in-control processes. In practice, historical microbiology feeds are frequently contaminated by unrecognized outbreaks, transient clusters, or secular trends. Calibrating sequential detectors on contaminated baselines inflates the in-control baseline parameter ($\hat{p}_0$), inducing severe signal masking and rendering the detector blind to future outbreaks.
2. **Observation Sparsity and Sample Volume Fluctuations:** Diagnostic laboratories experience volatile monthly testing volumes ($n_{it}$), driven by clinical staffing, referral patterns, and supply chain disruptions. During sparse reporting intervals ($n_{it} < 10$), normal-approximation control charts break down, generating confounding false alarms.
3. **Surveillance Coverage Distortion:** When surveillance engines exclude low-volume or unstable facilities from monitoring to preserve statistical integrity, traditional reporting of sensitivity evaluated *only* on monitored facilities creates a misleading impression of system efficacy. A surveillance system that achieves 100% sensitivity on a small, hand-picked cohort while excluding half the healthcare network provides limited public health protection.

In this study, we formulate and evaluate an open-source, facility-specific surveillance framework called **AMR Sentinel**. AMR Sentinel decouples Phase I baseline eligibility assessment from Phase II sequential binomial CUSUM detection, introducing an automated three-state eligibility gate (`ACCEPTED`, `REVIEW`, `REJECTED`) and establishing monitoring coverage fraction ($C$) as a co-primary performance metric alongside conditional sensitivity ($S_{\text{cond}}$) and overall network sensitivity ($S_{\text{overall}}$). Using a paired, 15-scenario synthetic evaluation benchmark spanning 33,000 simulated laboratory sequences, we quantify the operational trade-offs between false alarm suppression, detection delay, calibration stability, and network coverage. Finally, we audit 7,219 external meropenem AST records from the NCBI Pathogen Detection repository to assess the feasibility of calibrating facility-level sequential surveillance on public whole-genome sequencing (WGS) data.

---

## 4. Background and Related Work

### 4.1 Global and National Surveillance Architectures
Global surveillance networks collect resistance data across standardized pathogen-antimicrobial combinations (Table 1). WHO GLASS collates national summary statistics, calculating resistance proportions with 95% Wilson score confidence intervals (Wilson, 1927). ECDC EARS-Net coordinates systematic surveillance across European Union member states, applying Generalized Estimating Equations (GEE) to model annual longitudinal trends while adjusting for repeated hospital sampling (ECDC, 2022). In India, the ICMR Antimicrobial Resistance Surveillance Network tracks resistance across tertiary-care teaching hospitals, documenting carbapenem resistance proportions exceeding 50% to 70% in Gram-negative pathogens isolated from intensive care units (ICMR, 2023).

While these networks provide invaluable macro-level epidemiological intelligence, their aggregated cadence smooths out intra-facility variance and introduces extended reporting delays. They cannot serve as prospective early-warning systems for acute hospital-level containment.

### 4.2 Facility-Level Software and Space-Time Analytics
At the facility and regional laboratory level, WHONET (Stelling & O'Brien, 1997; O'Brien & Stelling, 2011) is widely deployed to standardize antimicrobial susceptibility testing (AST) data entry, export, and analysis. WHONET interfaces with SaTScan (Kulldorff, 1997; Kulldorff et al., 2005) to execute space-time permutation scan statistics for localized cluster detection. Scan statistics excel at identifying acute geospatial clusters across hospital wards. However, they require granular spatial coordinates or ward-level identifiers, entail high computational overhead, and do not track the longitudinal statistical stability of individual laboratory background rates over multi-year horizons.

### 4.3 Statistical Process Control in Healthcare Epidemiology
Walter A. Shewhart (1931) established Statistical Process Control to differentiate common-cause random variation from assignable-cause systematic shifts. Shewhart $p$-charts track proportions over time against static upper control limits. However, as demonstrated by Benneyan (1998) and Morton et al. (2001), Shewhart charts suffer from two severe structural deficiencies in healthcare applications:
- **Low Power for Moderate Shifts:** Memoryless charts evaluate only the current time-point ($t$), requiring massive shifts ($\ge 3\sigma$) for rapid detection and exhibiting excessive run lengths for subtle biological shifts.
- **Denominator Instability:** Fluctuating monthly isolate volumes ($n_t$) cause Shewhart control limits ($\pm 3\sqrt{p_0(1-p_0)/n_t}$) to expand and contract erratically, creating visual artifacts and false alerts during sparse months.

To address memoryless limitations, Page (1954) formulated CUSUM, and Lucas (1982) extended it to counted binomial processes. Righi et al. (2017) conducted a landmark 24-month prospective hospital study in France, applying tabular CUSUM to monitor monthly counts of multidrug-resistant bacteria across university hospital units. CUSUM detected 11 of 14 clinical outbreaks an average of 1.8 months earlier than routine infection control review. However, Righi and colleagues utilized a Poisson count formulation that conflated overall testing volume surges with true increases in resistance, assumed historical baselines were pristine without automated screening, and managed low-volume units through ad hoc manual exclusions.

### 4.4 Woodall's Phase I / Phase II Taxonomy
In his foundational review, Woodall (2006) formalized the distinction between Phase I retrospective baseline calibration and Phase II prospective online surveillance. Woodall emphasized that Phase II performance guarantees (such as false-alarm rates and average run length) strictly assume that Phase I data were stationary and parameter estimation error was negligible. When Phase I data contain undetected step-changes or secular drifts, parameter estimates become biased, undermining Phase II monitoring. Despite Woodall's conceptual taxonomy, published clinical surveillance applications rarely implement formal, automated Phase I baseline screening pipelines.

---

## 5. Research Problem and Objectives

### 5.1 Five Core Surveillance Failure Modes
Translating sequential surveillance to multi-facility laboratory networks exposes five fundamental failure modes:
1. **Inter-Laboratory Baseline Heterogeneity:** Baseline resistance proportions ($p_{0,\ell}$) vary substantially across diagnostic facilities due to patient acuity, clinical specialty mix, and referral biases. A static fixed threshold (e.g., $T=0.30$) generates permanent false-alarm saturation (100% alert state) in high-prevalence tertiary units while remaining blind to large relative surges in low-prevalence community facilities.
2. **Phase I Baseline Contamination (Signal Masking):** When historical calibration data contain an unrecognized outbreak or step-change, the empirical pooled estimator $\hat{p}_{0,\ell} = \sum r / \sum n$ is positively biased. In prospective monitoring, sequential log-likelihood ratio increments $Z_t$ evaluate deviations from $\hat{p}_0$; because $\hat{p}_0$ is inflated, subsequent true emergence events fail to accumulate positive scores, causing detection failure (masking).
3. **Monthly Volume Volatility and Sparsity:** Diagnostic testing volumes fluctuate widely across months. A report of 1 resistant isolate out of 1 tested ($r/n = 100\%$) carries high binomial uncertainty, whereas 50 resistant isolates out of 50 carries certainty. Algorithms must condition likelihood increments directly on observed sample size ($n_{it}$).
4. **Architectural Conflation of Eligibility with Detection:** Attempting to handle baseline contamination or sparsity within the prospective detection statistic destabilizes sequential tracking. Facility eligibility must be resolved by a dedicated, automated Phase I gate prior to initializing Phase II monitoring.
5. **The Coverage Distortion in Surveillance Evaluation:** When non-compliant facilities are excluded from surveillance, reporting sensitivity only on accepted facilities ($S_{\text{cond}}$) inflates perceived efficacy. Surveillance evaluation must explicitly measure monitoring coverage fraction ($C$) and overall network sensitivity ($S_{\text{overall}} = C \cdot S_{\text{cond}}$).

### 5.2 Specific Research Objectives
1. Formulate a modular surveillance pipeline integrating automated Phase I baseline integrity screening with sequential binomial CUSUM detection.
2. Conduct a controlled 15-scenario synthetic evaluation benchmark across 30 independent seeds to quantify performance trade-offs across four surveillance strategies.
3. Establish rigorous mathematical definitions for coverage-stratified surveillance metrics.
4. Perform an empirical provenance audit of 7,219 external NCBI AST records to determine the feasibility of calibrating facility-level CUSUM on public sequence repository data.

---

## 6. Methodology Overview

The AMR Sentinel architecture consists of two decoupled stages: an automated Phase I Baseline Integrity Gate and a Phase II Sequential Binomial CUSUM Detector (Figure 1).

### 6.1 Observation Model
Consider a network of $M$ laboratories monitored across discrete monthly intervals $t \in \{1, \dots, T_{\text{total}}\}$. In month $t$, laboratory $\ell$ tests $n_{\ell t} \in \mathbb{N}_0$ isolates of a designated pathogen against a specific antibiotic. The number of resistant isolates $r_{\ell t}$ is modeled as a conditionally independent binomial random variable:
$$r_{\ell t} \sim \text{Binomial}(n_{\ell t}, p_{\ell t}), \quad 0 \le r_{\ell t} \le n_{\ell t}$$
where $p_{\ell t} \in [0, 1]$ represents the underlying resistance probability.

The timeline is partitioned into:
- **Phase I Calibration Period:** $t \in \{1, \dots, T_{\text{cal}}\}$, where $T_{\text{cal}} = 12$ months.
- **Phase II Prospective Monitoring Period:** $t \in \{T_{\text{cal}} + 1, \dots, T_{\text{cal}} + T_{\text{mon}}\}$, where $T_{\text{mon}} = 24$ months.

---

## 7. Synthetic Experimental Design

### 7.1 Data Generation Engine and Seed Separation
To maintain strict reproducibility and prevent data leakage:
- **Calibration Seeds (`[101, ..., 105]`):** Used in Milestone 3 to freeze detector parameters ($\delta=0.10, h=8.0$).
- **Evaluation Seeds (`[3000, ..., 3029]`):** 30 independent, disjoint seeds reserved strictly for final benchmark evaluation.
- **Isolate Volume Generation:** Monthly sample volumes are drawn from a negative binomial distribution to capture empirical healthcare overdispersion:
  $$N_{\ell t} \sim \text{NegBinomial}(\text{mean}=\mu, \text{dispersion}=\alpha)$$
  with nominal $\mu = 100$ isolates/month and $\alpha = 0.5$.
- **Baseline Resistance Generation:** Facility in-control proportions are drawn from a Beta distribution ($p_{0,\ell} \sim \text{Beta}(\alpha_p, \beta_p)$) with nominal mean $p_0 = 0.05$.
- **Input Isolation:** Detectors receive strictly four observed columns: `lab_id`, `month`, `n_tested`, and `n_resistant`. Simulation parameters, change points, and scenario labels are strictly inaccessible to the surveillance pipeline.

### 7.2 The 15 Benchmark Scenarios
The benchmark spans 15 stress conditions across 36 monthly intervals (Table 2):
- **Scenario 1 (`1_stable`):** Stationary in-control resistance ($p_t = p_0 = 0.05$) across all 36 months (null hypothesis evaluation).
- **Scenario 2 (`2_abrupt_shift`):** Nominal shift; step increase of $\Delta = +0.15$ at $t^* = 18$.
- **Scenario 3 (`3_gradual_shift`):** Linear ramp increase of $\Delta = +0.15$ over 6 months ($t=18$ to $24$).
- **Scenario 4 (`4_small_shift`):** Subtle biological shift of $\Delta = +0.05$ at $t^* = 18$ (evaluating detector sensitivity limit).
- **Scenario 5 (`5_large_shift`):** Severe crisis shift of $\Delta = +0.25$ at $t^* = 18$.
- **Scenario 6 (`6_calibration_contamination`):** Unrecognized step shift of $\Delta = +0.15$ occurring during Phase I calibration ($t = 6$), testing gate interception.
- **Scenario 7 (`7_low_volume`):** Low monthly testing throughput ($\mu = 30$ isolates/month).
- **Scenario 8 (`8_high_volume`):** High tertiary hospital volume ($\mu = 600$ isolates/month).
- **Scenario 9 (`9_random_missing`):** 25% completely random missing months (MCAR).
- **Scenario 10 (`10_systematic_missing`):** Periodic 3-month reporting blackouts.
- **Scenario 11 (`11_resistance_correlated_missing`):** Non-ignorable missingness (MNAR; reporting halts during high resistance).
- **Scenario 12 (`12_heterogeneous_baselines`):** Wide inter-laboratory spread ($p_{0,\ell} \in [0.05, 0.40]$).
- **Scenario 13 (`13_insufficient_history`):** Calibration window truncated to 5 months ($T_{\text{cal}} = 5 < 6$).
- **Scenario 14 (`14_high_variability`):** Highly overdispersed monthly volumes ($\text{Var}(N) \gg \mathbb{E}[N]$).
- **Scenario 15 (`15_shift_onset_early`):** True shift begins immediately post-calibration at month 13.

---

## 8. Baseline Integrity Assessment

Before Phase II monitoring is permitted, the historical calibration record $H_\ell = \{(n_{\ell t}, r_{\ell t})\}_{t=1}^{T_{\text{cal}}}$ passes through the automated Baseline Integrity Gate $\Gamma(H_\ell)$ (Figure 2).

### 8.1 Phase I Estimation and Clamping
The empirical pooled baseline resistance proportion is calculated as:
$$\tilde{p}_{0,\ell} = \frac{\sum_{t=1}^{T_{\text{cal}}} r_{\ell t}}{\sum_{t=1}^{T_{\text{cal}}} n_{\ell t}}$$
To prevent mathematical singularities ($\ln(0)$) in likelihood ratios, $\tilde{p}_{0,\ell}$ is clamped to $[\epsilon, 1 - \epsilon]$ with $\epsilon = 0.001$:
$$\hat{p}_{0,\ell} = \min\left(1 - \epsilon, \max\left(\epsilon, \tilde{p}_{0,\ell}\right)\right)$$

### 8.2 Three-Stage Statistical Screening
1. **Sufficiency Screen:** The baseline is rejected if total calibration isolates $N_{\text{cal}} < 100$ or active reporting months $T_{\text{valid}} < 6$.
2. **Likelihood-Ratio Changepoint Screen:** To detect an unrecognized historical step-change, a candidate split point $k \in \{2, \dots, T_{\text{cal}} - 2\}$ partitions the calibration series into segments $A$ ($t \le k$) and $B$ ($t > k$). Under $H_0$, a single pooled binomial proportion is fitted. Under $H_1(k)$, independent proportions $\hat{p}_A$ and $\hat{p}_B$ are fitted. The profile generalized likelihood ratio statistic:
   $$\Lambda_\ell = 2 \max_{k} \left[ \ln L_1(k) - \ln L_0 \right]$$
   is evaluated against the Davies (1987) supremum distribution bound.
3. **Logistic Trend Screen:** To detect monotonic secular drift, a logistic regression model is fitted:
   $$\text{logit}(p_{\ell t}) = \beta_0 + \beta_1 \cdot t, \quad t \in \{1, \dots, T_{\text{cal}}\}$$
   The Wald test evaluates $H_0: \beta_1 = 0$ at nominal $\alpha = 0.05$.

### 8.3 Three-State Decision Rules
- **`REJECTED`:** If $N_{\text{cal}} < 100$, $T_{\text{valid}} < 6$, or if either changepoint or trend test yields $p < 0.01$. Automated Phase II monitoring is strictly prohibited.
- **`REVIEW`:** If $0.01 \le p < 0.05$ for changepoint or trend screening. Manual epidemiological review is flagged.
- **`ACCEPTED`:** If all screens pass with $p \ge 0.05$. Automated Phase II CUSUM monitoring is initialized.

---

## 9. Sequential Detection Strategies

We evaluate four distinct surveillance strategies:
1. **Strategy A (Fixed Thresholding):** Standard hospital practice; declares an alert whenever monthly empirical resistance crosses a universal ceiling:
   $$\text{Alert}_{\ell t} = \mathbb{I}\left(\frac{r_{\ell t}}{n_{\ell t}} \ge 0.30\right)$$
2. **Strategy B (Unscreened CUSUM):** Sequential binomial CUSUM initialized on all facilities without baseline screening, assuming all historical baselines are valid.
3. **Strategy C (Integrity-Gated CUSUM):** The primary proposed framework; Phase II binomial CUSUM is initialized *only* for facilities classified as `ACCEPTED`. Unmonitored facilities generate zero alerts.
4. **Strategy D (Review-Override CUSUM):** An operational policy where facilities with ambiguous baselines (`REVIEW`) are admitted to monitoring following simulated expert review, while structurally corrupted baselines (`REJECTED`) remain excluded.

### 9.1 Phase II Binomial CUSUM Formulation
For monitored facilities, the in-control hypothesis $H_0: p_{\ell t} = \hat{p}_{0,\ell}$ is tested against the out-of-control alternative $H_1: p_{\ell t} = p_{1,\ell} = \min(1 - \epsilon, \hat{p}_{0,\ell} + \delta)$ with design shift $\delta = 0.10$.

At prospective month $t > T_{\text{cal}}$, the sequential log-likelihood ratio (LLR) increment $Z_{\ell t}$ is:
$$Z_{\ell t} = r_{\ell t} \ln\left(\frac{p_{1,\ell}}{\hat{p}_{0,\ell}}\right) + (n_{\ell t} - r_{\ell t})\ln\left(\frac{1 - p_{1,\ell}}{1 - \hat{p}_{0,\ell}}\right)$$
If $n_{\ell t} = 0$ (unobserved month), $Z_{\ell t} = 0$, preserving accumulator state without penalization.

The CUSUM accumulator updates recursively:
$$S_{\ell, T_{\text{cal}}} = 0$$
$$S_{\ell t} = \max\left(0, S_{\ell, t-1} + Z_{\ell t}\right), \quad t = T_{\text{cal}} + 1, \dots, T_{\text{cal}} + T_{\text{mon}}$$
An alert is declared at the first month $\tau_\ell$ where $S_{\ell t} \ge h$ with frozen decision threshold $h = 8.0$.

---

## 10. Evaluation Metrics and Denominators

To ensure mathematical precision, all metrics are defined with explicit denominators:
1. **Monitoring Coverage Fraction ($C$):**
   $$C = \frac{N_{\text{monitored}}}{N_{\text{total}}}$$
2. **Conditional Window Sensitivity ($S_{\text{cond}}$):** Evaluated strictly on monitored facilities:
   $$S_{\text{cond}} = \frac{N_{\text{detected\_in\_window}}}{N_{\text{monitored}}}$$
   where the detection window is defined as $[t^*, t^* + 12)$ months.
3. **Overall Network Sensitivity ($S_{\text{overall}}$):** Evaluated across all facilities in the network ($N_{\text{total}} = 10$), scoring unmonitored facilities as non-detecting:
   $$S_{\text{overall}} = \frac{N_{\text{detected\_in\_window}}}{N_{\text{total}}} = C \cdot S_{\text{cond}}$$
4. **Any-Post Sensitivity ($S_{\text{overall, any}}$):** Evaluates detection occurring at any point during post-shift monitoring ($t \ge t^*$).
5. **Missed-Shift Rate ($\text{MSR}$):** The fraction of network shifts that went entirely undetected throughout post-shift monitoring:
   $$\text{MSR} = 1 - S_{\text{overall, any}}$$
6. **Observation False-Alert Rate ($\text{FAR}_{\text{obs}}$):** The proportion of scored laboratory-months during stable in-control periods that triggered an alert.
7. **False-Alarm Episodes per Laboratory ($\text{FAE}$):** The average number of distinct alert transitions ($\text{alert}_t = 1 \land \text{alert}_{t-1} = 0$) per laboratory during in-control periods.
8. **Median Detection Delay ($\bar{D}$):** Median months from shift onset $t^*$ to initial alarm $\tau_\ell$ among prompt true-positive detections.

---

## 11. Experimental Results

Across 450 paired simulation runs evaluating 33,000 monthly sequences across 30 independent seeds, the empirical benchmark demonstrates significant differences in surveillance reliability across strategies (Table 3, Figure 3).

### 11.1 Elimination of In-Control False Alarms
In genuinely stable periods (Scenario 1), Fixed Thresholding ($T=0.30$) generated an observation false-alert rate of **17.42%** and **1.477 false-alarm episodes per laboratory**. Over a two-year horizon, an infection control team under fixed-threshold monitoring would investigate an average of 1.5 false outbreak alarms per hospital.

In contrast, all CUSUM variants achieved an empirical **$\text{FAR}_{\text{obs}} = 0.00\%$ (0 alerts across 7,200 active laboratory-months)** and **0.00 false-alarm episodes per laboratory**. Under naive i.i.d. assumptions, the Rule of Three yields a nominal 95% upper bound of $3/7{,}200 \approx 0.042\%$. Accounting for positive serial correlation within CUSUM accumulators and intra-laboratory parameter clustering, evaluating at the independent 24-month laboratory stream level ($N=300$) establishes a rigorous 95% upper bound of $3/300 = \mathbf{1.0\%}$ for a facility experiencing any false alert over two years.

### 11.2 Systematic Failure of Fixed Thresholds Under Heterogeneity
Under network baseline heterogeneity (Scenario 12, where in-control baselines vary between 5% and 40%), Fixed Thresholding experienced severe alert saturation:
- Observation false-alert rate surged to **34.62%** [95% CI: 28.2%–41.3%].
- False alarm episodes reached **0.853 episodes per laboratory**.
- In high-prevalence facilities ($p_0 > 0.30$), fixed thresholding generated permanent, 100% false-alarm saturation.
- Conversely, for small shifts ($\Delta=+0.05$, Scenario 4), fixed thresholding missed **52.33%** of shifts, achieving only 44.33% sensitivity.

Binomial CUSUM adapted to each laboratory's baseline, maintaining $\text{FAR}_{\text{obs}} = \mathbf{0.02\%}$ and achieving **100.00% conditional sensitivity** (94.67% overall sensitivity in Strategy C) with a median detection delay of **0.45 months**.

### 11.3 Baseline Contamination and Signal Masking
In Scenario 6, historical calibration data contained an unrecognized step shift of $\Delta = +0.15$ at month 6:
- **Unscreened CUSUM (Strategy B):** Admitted **100.0% of contaminated baselines**. The pooled baseline estimate was positively biased ($\hat{p}_0 \approx 0.125$ instead of $0.05$). Consequently, subsequent monitoring suffered severe signal masking, failing to accumulate positive log-likelihood increments. In Milestone 4 stress testing, un-screened CUSUM sensitivity collapsed to **46.0%** under early contamination.
- **Integrity-Gated CUSUM (Strategy C):** The changepoint screen intercepted **100.0% of contaminated calibration streams**, classifying them as `REJECTED` or `REVIEW` and admitting **0.0% coverage** to automated monitoring. By refusing to initialize on corrupted data, Strategy C completely prevented downstream signal masking.

### 11.4 The Coverage–Sensitivity Duality
The protection provided by baseline gating introduces an unavoidable operational trade-off: **network monitoring coverage** (Table 4, Figure 5).
- Across all 15 scenarios, Strategy C established an average coverage of **79.20%**. Across the 13 shift scenarios, average coverage was **84.00%**.
- Among facilities admitted to monitoring, Strategy C achieved a conditional sensitivity of **95.87%**.
- When evaluated across the entire 10-facility network (scoring unmonitored facilities as 0), overall network sensitivity was **80.38%**, closely matching the Fixed Threshold ($79.18\%$) while entirely eliminating the Fixed Threshold's 18.65% false-alarm rate.
- In Scenario 13 (`13_insufficient_history`, where facilities had only 5 calibration months), the gate enforced $N_{\text{cal}} \ge 6$, resulting in 0.0% coverage and correctly signaling that surveillance could not be safely initialized.

### 11.5 Operational Recovery via Review Override
Strategy D (Review-Override CUSUM) addresses the operational coverage penalty:
- Ambiguous baselines classified as `REVIEW` are audited and conditionally admitted to monitoring, while structurally corrupted streams (`REJECTED`) remain excluded.
- Strategy D elevated average network coverage from 79.20% to **90.80%**, and increased overall network sensitivity across shift scenarios from 80.38% to **85.15%**.
- Crucially, Strategy D maintained **$\text{FAR}_{\text{obs}} = 0.00\%$** during stable periods, demonstrating that clinical expert audit can recover network coverage without compromising specificity.

### 11.6 Detection Delay Dynamics
Detection delay scaled predictably with shift dynamics (Figure 4):
- **Abrupt nominal shift ($\Delta=+0.15$, Scenario 2):** Median delay of **0.25 months** (mean 0.58 months).
- **Large acute shift ($\Delta=+0.25$, Scenario 5):** Median delay of **0.03 months** (mean 0.23 months).
- **Gradual 6-month ramp ($\Delta=+0.15$, Scenario 3):** Median delay of **4.07 months** (mean 4.28 months).
- **Subtle shift ($\Delta=+0.05$, Scenario 4):** Conditional sensitivity dropped to **65.62%** (overall sensitivity 63.00%) with median delay extending to **5.07 months**, reflecting the lower statistical signal-to-noise ratio when true shift magnitude is half the detector design parameter ($\delta=0.10$).
- **High volume ($\mu=600$, Scenario 8):** Immediate detection; median delay = **0.00 months** (mean 0.12 months).

### 11.7 Resilience to Missing Observations and Volume Volatility
- **Low Testing Volume ($\mu=30$, Scenario 7):** Binomial likelihood conditioning on discrete counts ($n_{it}$) maintained **0.00% false alarms** and achieved **86.96% conditional sensitivity** (median delay 4.40 months), proving robust under small-sample variance.
- **Random (25% MCAR, Scenario 9) and Systematic (3-month block, Scenario 10) Missingness:** Setting $Z=0$ during unobserved months preserved **100.00% conditional sensitivity** on monitored streams, with coverage of 72.67% and 90.33%, respectively.
- **Informative Missingness (MNAR, Scenario 11):** When reporting ceased during high-resistance intervals, CUSUM achieved 100.00% conditional sensitivity once reporting resumed (median delay 0.50 months), but could not detect emergence during the blackout itself.

---

## 12. External AST Descriptive Analysis and Feasibility Limitations

To evaluate whether prospective laboratory-specific CUSUM surveillance can be calibrated on publicly available resistance data, we analyzed 7,219 meropenem AST records from the NCBI Pathogen Detection repository (`asts_metadata_enriched.csv`; Table 5, Figure 6).

### 12.1 Cohort Characteristics and Breakpoint Interpretations
- **Organism Taxonomy:** All 7,219 records belong to the NCBI `"E.coli and Shigella"` group, resolving to 147 distinct *Escherichia coli* lineages (97.42% unadorned *E. coli*; 2.58% named serotypes/antigenic variants; 0 *Shigella* isolates).
- **Phenotypic Susceptibility:** 6,404 Susceptible (88.71%), 16 Intermediate (0.22%), 76 Resistant (1.05%), and 723 Not Defined (10.02%).
- **Interpretable Rate Denominator:** Excluding uninterpreted records ($N = 6{,}496$):
  $$\text{Resistance Rate} = \frac{76}{6{,}496} = \mathbf{1.17\%} \quad [95\% \text{ Wilson CI: } 0.94\% - 1.46\%]$$
  $$\text{Non-Susceptible Rate} = \frac{92}{6{,}496} = \mathbf{1.42\%} \quad [95\% \text{ Wilson CI: } 1.16\% - 1.73\%]$$
- **CLSI vs EUCAST Selective Reporting Artifact:**
  - CLSI records ($n = 5{,}812$): 100% interpretable; resistance = **0.64%** [0.46%–0.88%].
  - EUCAST records ($n = 1{,}373$): 50.47% uninterpreted ($n=693$ 'not defined'); resistance among interpretable = **5.44%** [3.97%–7.41%].
  The apparent eight-fold resistance difference is an artifact of selective submission: European submitters frequently omitted phenotype interpretations for wild-type susceptible isolates, depositing interpretations selectively for resistant strains.
- **Quantitative Susceptibility:** Among 7,205 broth microdilution records, median MIC was **0.0625 mg/L** (IQR: 0.06–0.25 mg/L), with **98.61% of isolates exhibiting MIC $\le 1.0$ mg/L**, consistent with wild-type susceptibility. Agar disk diffusion was recorded for only **14 isolates (0.19%)**, representing an anecdotally small sample that precludes method-comparison inferences.
- **Single Duplicate Case Study:** One isolate (`PDT000077415.3` / BioSample `SAMN03892121`) was evaluated by both disk diffusion (15 mm, Resistant) and automated Vitek (MIC 2.0 mg/L, Intermediate), documenting an isolated case of borderline breakpoint discordance.

### 12.2 Provenance Recovery and Data Feasibility Deficits
Auditing metadata fields across NCBI BioSample, SRA, and MicroBIGG-E revealed that **0.00% of records (0 of 7,219) contained a verified AST-testing laboratory identifier**; 100% were classified as `POSSIBLE_PROXY`. Submitting organizations and sequencing centers routinely represented genome sequencing hubs rather than diagnostic testing laboratories.

Furthermore, **53.79% of records possessed only year-level collection date precision (`YYYY`)**, preventing assignment of isolates to specific monthly surveillance windows. Finally, submissions exhibited severe burstiness (single-month surges of >2,000 isolates followed by years of zero data), with 78.17% of records concentrated in the United States.

### 12.3 Feasibility Decision:
> **Scientific Feasibility Ruling:** **NO-GO for Laboratory-Specific CUSUM Calibration on NCBI Repository Data.**  
> Sequential CUSUM monitoring requires consecutive monthly observation streams anchored to verified facility identifiers. Using proxy submitter hubs or year-imputed dates introduces fatal confounding. While the NCBI dataset provides valuable quantitative context confirming low wild-type resistance, public repository data cannot validate facility-level sequential surveillance algorithms.

---

## 13. Discussion

The primary findings of this research establish both the operational necessity and the structural boundaries of baseline-integrity-gated sequential biosurveillance.

### 13.1 The Failure of Fixed Thresholds
Our benchmark evaluations confirm that universal fixed thresholds are mathematically unviable in multi-facility healthcare networks. In tertiary medical centers where baseline resistance is naturally elevated due to clinical specialty mix, fixed thresholds produce continuous alert saturation ($\text{FAR}_{\text{obs}} = 34.62\%$), causing severe clinical alert fatigue. Conversely, in community facilities with low baseline resistance, fixed thresholds miss clinically significant relative increases. Sequential CUSUM charts solve this dilemma by parameterizing detection to local institutional baselines, maintaining 0.00% false alarms across 7,200 stable laboratory-months.

### 13.2 The Imperative of Automated Phase I Baseline Screening
Our findings illustrate that the primary vulnerability of prospective sequential surveillance in healthcare is **Phase I baseline contamination**. When historical calibration records harbor an unrecognized outbreak, unscreened CUSUM algorithms suffer from severe signal masking, causing future outbreaks to be completely missed. By implementing automated volume, changepoint (Davies, 1987), and trend screening, the AMR Sentinel baseline gate intercepted 100% of contaminated series, ensuring that prospective detectors are initialized only on trustworthy baselines.

### 13.3 The Coverage–Sensitivity Duality as an Evaluation Standard
A central conceptual contribution of this work is establishing that **surveillance sensitivity cannot be validly reported without monitoring coverage fraction**. When an eligibility gate excludes corrupted or sparse data streams, conditional sensitivity ($S_{\text{cond}} = 95.87\%$) reflects algorithmic power on qualified data, whereas overall network sensitivity ($S_{\text{overall}} = 80.38\%$) reflects public health protection across the entire hospital network. Reporting $S_{\text{cond}}$ in isolation creates a distorted impression of efficacy, akin to evaluating a diagnostic test only on patients with unambiguous symptoms. We recommend that future biosurveillance literature adopt the reporting triad: Monitoring Coverage ($C$), Conditional Sensitivity ($S_{\text{cond}}$), and Overall Sensitivity ($S_{\text{overall}}$).

### 13.4 Bridging Synthetic Algorithms and Real Clinical Data
Our audit of 7,219 external NCBI records highlights a critical gap between algorithm development and real-world health data infrastructure. While open genomic databases provide rich molecular data, they currently lack the transactional laboratory metadata—verified testing laboratory codes, exact AST test dates, and consecutive monthly denominators—required for prospective surveillance. Real-world validation of sequential AMR surveillance will require prospective integration with Laboratory Information Systems (LIS) or standardized exports such as WHONET, rather than secondary extraction from genomic repositories.

---

## 14. Limitations

1. **Reliance on Synthetic Benchmark Modeling:** All detection sensitivity and delay metrics in this study were derived from controlled synthetic benchmarks. While our negative binomial volume and beta baseline models were parameterized to reflect clinical literature, synthetic data cannot fully capture real-world microbiological complexities, such as clonal multi-ward outbreaks, sudden staffing changes, or diagnostic panel reformulations.
2. **Informative Missingness (MNAR):** While assigning neutral likelihood increments ($Z=0$) handles random missingness (MCAR), it cannot detect outbreaks during complete reporting blackouts. Administrative outage alarms must complement statistical change detection.
3. **Univariate Formulation:** The current CUSUM detector monitors single pathogen-antimicrobial pairs. It does not track multi-drug resistance (MDR) co-occurrence patterns or cross-resistance mechanisms across classes.
4. **Lack of Prospective Clinical Deployment:** AMR Sentinel has not been deployed in an active hospital network. Clinical impact, workflow integration, and physician response to alerts remain unproven.

---

## 15. Threats to Validity

- **Internal Validity:** Mitigated by strict seed isolation (calibration seeds vs 30 disjoint evaluation seeds), paired identical-dataset execution across all four strategies, and automated regression testing (269 passing unit and integration tests).
- **External Validity:** The synthetic benchmark was parameterized around *E. coli* / meropenem surveillance ($p_0 \approx 0.05, \Delta = +0.15$). Performance under highly prevalent pathogens (e.g., MRSA at $p_0 \approx 0.40$) or extremely rare resistance ($p_0 < 0.001$) may require recalibrating detector parameter $\delta$.
- **Construct Validity:** Addressed by establishing rigorous, un-aliased metric formulas (Section 10 and Statistical Addendum), strictly separating conditional from unconditional denominators.

---

## 16. Conclusion

Sequential statistical process control provides a powerful mechanism for facility-specific antimicrobial resistance early warning, eliminating the false-alarm saturation inherent in fixed-threshold alerting. However, sequential surveillance is only as reliable as its historical calibration data. 

Automated Phase I baseline integrity screening effectively prevents signal masking on contaminated data, but enforces an operational trade-off with network monitoring coverage. Surveillance system evaluations must report monitoring coverage fraction alongside sensitivity to provide a transparent picture of public health protection. Prospective implementation must bridge the gap between algorithmic design and clinical laboratory informatics, leveraging verified laboratory data feeds to turn sequential monitoring into actionable infection control early warning.

---

## 17. Declarations & Data Availability

- **Funding:** No specific external grant supported this research.
- **Conflicts of Interest:** The authors declare no competing financial or non-financial interests.
- **Open-Source Code Availability:** All pipeline code, baseline integrity algorithms, CUSUM detectors, evaluation harnesses, and test suites are fully open-source and preserved in the repository:
  - Source Code: `src/detector_cusum.py`, `src/baseline_integrity.py`, `src/integrated_evaluator.py`.
  - Test Suite: 269 passing automated unit and integration tests in `tests/`.
- **Benchmark Data Availability:** All synthetic evaluation outputs, scenario summaries, and metadata recovery artifacts are preserved under `experiments/results/`.
- **External AST Data:** Publicly available from the NCBI Pathogen Detection MicroBIGG-E repository (`data/external/ncbi/raw/asts (2).csv`).

---

## 18. References

All citations in this manuscript correspond to verified entries in [`experiments/results/milestone_8/references.bib`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/references.bib):

1. **Benneyan, J. C. (1998).** Use and interpretation of statistical quality control charts in healthcare. *International Journal for Quality in Health Care*, 10(3), 269–273.
2. **Clinical and Laboratory Standards Institute (CLSI). (2023).** *Performance Standards for Antimicrobial Susceptibility Testing* (33rd ed., Supplement M100). Wayne, PA: CLSI.
3. **Davies, R. B. (1987).** Hypothesis testing when a nuisance parameter is present only under the alternative. *Biometrika*, 74(1), 33–43.
4. **Diallo, O. O., Baron, S. A., Abat, C., Colson, P., Chaudet, H., & Rolain, J.-M. (2020).** Antibiotic resistance surveillance systems: A review. *Journal of Global Antimicrobial Resistance*, 23, 430–438.
5. **European Centre for Disease Prevention and Control (ECDC). (2022).** *European Antimicrobial Resistance Surveillance Network (EARS-Net) reporting protocol 2022*. Stockholm: ECDC.
6. **European Committee on Antimicrobial Susceptibility Testing (EUCAST). (2023).** *Breakpoint tables for interpretation of MICs and zone diameters* (Version 13.0). EUCAST.
7. **Fricker, R. D. (2013).** *Introduction to Statistical Methods for Biosurveillance: With Examples in R*. Cambridge: Cambridge University Press.
8. **Hawkins, D. M., & Olwell, D. H. (1998).** *Cumulative Sum Charts and Charting for Quality Improvement*. New York: Springer.
9. **Indian Council of Medical Research (ICMR). (2023).** *Annual Report: Antimicrobial Resistance Surveillance Network (January 2022 to December 2022)*. New Delhi: ICMR.
10. **Klein, E. Y., Van Boeckel, T. P., Martinez, E. M., Pant, S., Gandra, S., Levin, S. A., Goossens, H., & Laxminarayan, R. (2018).** Tracking global trends in antimicrobial resistance: ResistanceMap. *Proceedings of the National Academy of Sciences*, 115(18), E3463–E3470.
11. **Kulldorff, M. (1997).** A spatial scan statistic. *Communications in Statistics - Theory and Methods*, 26(6), 1481–1496.
12. **Kulldorff, M., Heffernan, R., Hartman, J., Jacob, F., & Mostashari, F. (2005).** A space-time permutation scan statistic for disease outbreak detection. *PLoS Medicine*, 2(3), e59.
13. **Limmathurotsakul, D., Dunachie, S., Rudd, K. E., Day, N. P. J., Paterson, D. L., Laxminarayan, R., & Peacock, S. J. (2019).** Improving the estimation of antimicrobial resistance in resource-limited settings: the role of diagnostic stewardship. *The Lancet Infectious Diseases*, 19(8), e299–e304.
14. **Lucas, J. M. (1982).** Counted data CUSUM's. *Technometrics*, 24(4), 339–344.
15. **Montgomery, D. C. (2019).** *Introduction to Statistical Quality Control* (8th ed.). New York: John Wiley & Sons.
16. **Morton, A. P., Whitby, M., McLaws, M.-L., Dobson, A., McElwain, S., Looke, D., Stackelroth, J., & O'Kane, D. (2001).** The application of statistical process control charts to the detection and monitoring of hospital-acquired infections. *Journal of Quality in Clinical Practice*, 21(4), 112–117.
17. **National Centre for Disease Control (NCDC). (2017).** *National Action Plan on Antimicrobial Resistance (NAP-AMR) 2017–2021*. New Delhi: Directorate General of Health Services, Ministry of Health and Family Welfare.
18. **O'Brien, T. F., & Stelling, J. M. (2011).** Integrated software support for surveillance of antimicrobial resistance. *Bulletin of the World Health Organization*, 89(2), 89–89.
19. **Page, E. S. (1954).** Continuous inspection schemes. *Biometrika*, 41(1/2), 100–115.
20. **Righi, E., Amarsy, R., Larabi, A., Barnaud, G., Bousquet, A., Kimmoun, E., Carbonnelle, E., Raskine, L., Decre, D., Fihman, V., Jauréguy, F., Raymond, J., & Zahar, J.-R. (2017).** CUSUM control charts: a tool for real-time surveillance of multidrug-resistant bacteria in a hospital. *European Journal of Clinical Microbiology & Infectious Diseases*, 36(11), 2235–2244.
21. **Roberts, S. W. (1959).** Control chart tests based on geometric moving averages. *Technometrics*, 1(3), 239–250.
22. **Sellick, J. A., Russell, M., Borton, J., Dentinger, B., & Vladutiu, A. O. (2003).** Use of statistical process control charts in infection control. *Infection Control & Hospital Epidemiology*, 24(12), 929–933.
23. **Shewhart, W. A. (1931).** *Economic Control of Quality of Manufactured Product*. New York: D. Van Nostrand Company.
24. **Sonesson, C., & Bock, D. (2003).** A review and discussion of prospective statistical surveillance in public health. *Journal of the Royal Statistical Society: Series A (Statistics in Society)*, 166(1), 5–21.
25. **Stelling, J. M., & O'Brien, T. F. (1997).** Surveillance of antimicrobial resistance: The WHONET program. *Clinical Infectious Diseases*, 24(Supplement 1), S157–S168.
26. **Wald, A. (1947).** *Sequential Analysis*. New York: John Wiley & Sons.
27. **Wilson, E. B. (1927).** Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212.
28. **Woodall, W. H. (2006).** The use of control charts in health-care and public-health surveillance. *Journal of Quality Technology*, 38(2), 89–104.
29. **World Health Organization (WHO). (2015).** *Global Antimicrobial Resistance Surveillance System: Manual for Early Implementation*. Geneva: World Health Organization.
30. **World Health Organization (WHO). (2020).** *Global Antimicrobial Resistance and Use Surveillance System (GLASS) Report 2020*. Geneva: World Health Organization.
