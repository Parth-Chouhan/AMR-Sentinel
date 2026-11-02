# AMR Sentinel — Milestone 8.2: Research Problem Formulation
## Reliable Laboratory-Specific Antimicrobial Resistance Surveillance Under Baseline Contamination and Volume Volatility

**Document Version:** 1.0  
**Date:** November 2026  
**Status:** Completed  
**Milestone:** 8.2 — Literature Review & Problem Formulation  
**Workspace:** `AMR Sentinel`  
**Referenced BibTeX:** [`experiments/results/milestone_8/references.bib`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/references.bib)  
**Literature Review:** [`experiments/results/milestone_8/literature_review.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/literature_review.md)

---

## 1. Executive Summary and Problem Context

Antimicrobial resistance (AMR) surveillance systems must balance two competing operational demands: detecting genuine emergent resistance shifts as rapidly as possible, while suppressing false alarms that induce alert fatigue among infection control teams. In hospital and diagnostic networks, resistance proportions exhibit marked inter-laboratory heterogeneity. A facility serving an intensive care or burn unit may maintain a stationary baseline resistance proportion of 40% to 50% for carbapenem-resistant *Enterobacteriaceae*, whereas a community-based diagnostic center may operate at 5% to 8%.

Traditional fixed-threshold surveillance (e.g., triggering an alert whenever resistance exceeds a universal 10% or 20% cut-off) completely breaks down in heterogeneous networks. In high-prevalence facilities, fixed thresholds generate permanent false alarms (100% alarm rates), while in low-prevalence facilities, they remain blind to massive relative increases that stay below the arbitrary ceiling.

Statistical Process Control (SPC), specifically the sequential Cumulative Sum (CUSUM) control chart, provides a theoretically rigorous mechanism for tracking laboratory-specific deviations relative to each facility's own historical baseline. However, translating sequential change detection to routine microbiological surveillance exposes five fundamental scientific problems that have remained unresolved in published literature:
1. Heterogeneous baseline resistance profiles across laboratories invalidate fixed-threshold systems.
2. Calibration on contaminated historical data masks future resistance shifts.
3. Monthly sample volume volatility, seasonal surges, and data sparsity destabilize sequential detectors.
4. Baseline eligibility evaluation is methodologically distinct from prospective change detection.
5. Surveillance sensitivity is mathematically meaningless without explicit accounting of monitoring coverage.

This document formally specifies each problem, details the exact mathematical formulation of the surveillance process, documents the empirical and synthetic evidence supporting each formulation, and bounds the scientific claims of the AMR Sentinel framework.

---

## 2. Five Core Problem Statements

### Problem 1: Fixed Thresholds Fail Under Laboratory Baseline Heterogeneity

In a multi-facility healthcare network, diagnostic laboratories exhibit distinct in-control baseline resistance proportions $p_{0,i}$ due to differences in patient demographics, clinical specialty mix, local prescribing guidelines, and referral severity.

When a centralized surveillance authority applies a uniform, static threshold $T \in (0, 1)$ across all facilities:
- **False-Alarm Saturation:** For any facility $i$ where the true in-control baseline exceeds the threshold ($p_{0,i} > T$), the facility experiences a permanent, continuous alert state. In Milestone 6 synthetic evaluations (Scenario 02: High Baseline Prevalence $p_0=0.35$ with a 15% fixed threshold), fixed thresholding generated an in-control false alarm rate of **100.0%**, rendering the alert stream clinically useless.
- **Outbreak Blindness (False Negatives):** For any facility $j$ where $p_{0,j} \ll T$, a major acute outbreak can occur (e.g., $p_t$ surging from 2% to 8%) without crossing the fixed threshold $T=0.15$. The surveillance system fails to signal the emergence event.
- **Core Requirement:** Surveillance algorithms must be parameterized to facility-specific in-control baselines ($p_{0,i}$), measuring deviations relative to historical institutional behavior rather than arbitrary static ceilings.

---

### Problem 2: Calibration on Contaminated Historical Data Masks Future Resistance Shifts

Sequential change detectors (such as CUSUM and EWMA) require a historical calibration window ($T_{\text{cal}}$) to estimate the in-control parameter $\hat{p}_{0,i}$ ("Phase I" in SPC taxonomy; Woodall, 2006). Existing surveillance applications assume this historical reference period is in-control, pristine, and stationary.

In real-world microbiological data, historical records are frequently contaminated by:
1. **Unrecognized Historical Outbreaks / Step-Changes:** A cluster that occurred during the calibration window shifts the empirical mean upward.
2. **Pre-Existing Monotonic Trends:** A gradual secular drift in resistance throughout the calibration period.

#### The Mathematical Mechanism of Signal Masking
When calibration data contain an unrecognized historical outbreak, the empirical pooled estimator:
$$\hat{p}_{0,i} = \frac{\sum_{t=1}^{T_{\text{cal}}} r_{it}}{\sum_{t=1}^{T_{\text{cal}}} n_{it}}$$
is positively biased ($\hat{p}_{0,i} > p_{0,i}^{\text{true}}$).

In prospective Phase II monitoring, the sequential log-likelihood ratio increment $Z_{it}$ is defined as:
$$Z_{it} = r_{it} \ln\left(\frac{p_{1,i}}{\hat{p}_{0,i}}\right) + (n_{it} - r_{it}) \ln\left(\frac{1 - p_{1,i}}{1 - \hat{p}_{0,i}}\right)$$
where $p_{1,i} = \hat{p}_{0,i} + \delta$.

Because the denominator $\hat{p}_{0,i}$ is inflated:
- When a genuine outbreak occurs post-calibration ($p_{\text{outbreak}} \approx p_{0,i}^{\text{true}} + \delta$), the observed resistance $r_{it}/n_{it}$ does not substantially exceed the inflated $\hat{p}_{0,i}$.
- The log-likelihood increment $Z_{it}$ remains negative or near zero.
- The CUSUM decision statistic $S_{it} = \max(0, S_{i,t-1} + Z_{it})$ remains near zero and fails to cross the decision boundary $h$.

In Milestone 4 stress testing, standard un-gated CUSUM operating on data with calibration contamination experienced a collapse of post-calibration sensitivity to **46.0%** under month-3 contamination (and down to 10.0% in seed 13). In Milestone 6 benchmarks, un-screened CUSUM admitted 100% of contaminated baselines (Scenario 6), whereas Integrity-Gated CUSUM intercepted 100% of contaminated streams (0% coverage), completely preventing detector initialization on corrupted series.

---

### Problem 3: Missingness, Volume Volatility, and Observation Sparsity Confound Sequential Detection

Clinical laboratories do not process a uniform number of isolates each month. Monthly isolate volume $n_{it}$ fluctuates widely due to seasonal variations, staffing levels, reagent stock-outs, or referral disruptions. Furthermore, smaller community facilities experience periodic sparse months where $n_{it} \in [0, 5]$.

This volume volatility introduces three distinct statistical vulnerabilities:
1. **Information-Poor Sparse Observations:** A monthly record of $r_{it}=1, n_{it}=1$ yields an empirical proportion of 100%, but carries immense binomial variance. In contrast, $r_{it}=50, n_{it}=50$ carries high statistical certainty. Control schemes that operate on raw proportions without weighting by sample volume $n_{it}$ generate severe false alarms during low-volume intervals.
2. **Missing Temporal Intervals:** When a laboratory fails to report for 1–3 months ($n_{it}=0$), naive time-series models break down. A sequential detector must distinguish between true zeros ($r_{it}=0, n_{it}=25$; zero resistance among 25 tested isolates) and missing observations ($n_{it}=0$; zero isolates tested).
3. **Phase I Under-Sampling:** When a facility's cumulative calibration sample size is low ($N_{\text{cal}} = \sum_{t=1}^{T_{\text{cal}}} n_{it} < 100$), the parameter variance $\text{Var}(\hat{p}_{0,i})$ is large, propagating severe estimation error into Phase II control limits and causing unpredictable in-control run lengths.

---

### Problem 4: Baseline Eligibility Is Methodologically Distinct From Sequential Change Detection

In statistical literature, detection performance is traditionally evaluated under the assumption that the underlying process satisfies model preconditions. In real-world surveillance networks, many data streams are structurally ineligible for sequential monitoring.

A fundamental conceptual error in surveillance system design is attempting to resolve baseline contamination or sparsity *inside* the Phase II detection statistic.

#### The Three-State Architectural Decoupling
Baseline evaluation must be decoupled from detection. Before any sequential detector is initialized, a facility's historical calibration record must pass through an automated **Baseline Integrity Gate** evaluating three distinct criteria:
1. **Volume and Continuity Sufficiency:** $N_{\text{cal}} \ge N_{\min}$ and $T_{\text{valid}} \ge T_{\min}$.
2. **Changepoint Stability:** The absence of statistically significant structural step-changes during the calibration window (evaluated via an exact binomial generalized likelihood ratio changepoint test).
3. **Trend Stability:** The absence of statistically significant monotonic drifts during the calibration window (evaluated via logistic regression on time).

The gate returns a discrete 3-state classification:
- **`ACCEPTED`:** The baseline satisfies all stability and volume criteria. Phase II CUSUM monitoring is automatically enabled.
- **`REVIEW`:** The baseline exhibits marginal stability or minor non-stationarity. Manual epidemiological audit or targeted baseline window trimming is recommended before surveillance activation.
- **`REJECTED`:** The baseline contains severe structural contamination (e.g., highly significant step-change or strong trend) or insufficient sample volume. Automated sequential monitoring is prohibited.

Decoupling eligibility from detection ensures that CUSUM control limits are never fitted to corrupted historical baselines.

---

### Problem 5: Surveillance Sensitivity Is Meaningless Without Explicit Monitoring Coverage Accounting

When a baseline integrity gate is introduced, non-compliant facilities are excluded (`REJECTED`) from automated monitoring. This creates a potential reporting distortion: an algorithm could appear to achieve "100% sensitivity" simply by rejecting all difficult, noisy, or borderline facilities.

To prevent this distortion, surveillance system evaluation must strictly decouple and simultaneously report two complementary metrics:
1. **Monitoring Coverage Fraction ($C$):**
   $$C = \frac{\text{Number of facilities passing baseline eligibility gate}}{\text{Total number of candidate facilities in network}} = \frac{|\{i : \Gamma(H_i) = \text{ACCEPTED}\}|}{M}$$
2. **Conditional Sensitivity ($S_{\text{cond}}$):** The sensitivity of the sequential detector evaluated *only* on the subset of facilities that were accepted for monitoring.
3. **Overall (Unconditional) Network Sensitivity ($S_{\text{overall}}$):**
   $$S_{\text{overall}} = C \cdot S_{\text{cond}}$$

Reporting $C$ alongside $S_{\text{cond}}$ ensures complete transparency: a system cannot claim high efficacy without disclosing the proportion of the clinical network it is capable of safely monitoring.

---

## 3. Mathematical Problem Formulation

This section specifies the exact mathematical notation and algorithmic equations utilized throughout AMR Sentinel.

### 3.1 Observation Model
Let $M$ denote the number of diagnostic laboratories in a surveillance network. For each laboratory $i \in \{1, \dots, M\}$ and discrete monthly time step $t \in \{1, \dots, T\}$, the laboratory tests $n_{it} \in \mathbb{N}_0$ isolates of a designated pathogen against a specific antimicrobial agent.

The number of resistant isolates $r_{it}$ is modeled as a conditionally independent binomial random variable:
$$r_{it} \sim \text{Binomial}(n_{it}, p_{it}), \quad 0 \le r_{it} \le n_{it}$$
where $p_{it} \in [0, 1]$ is the latent, true resistance probability for laboratory $i$ at month $t$.

The observation timeline is partitioned into two disjoint intervals:
1. **Phase I Calibration Period:** $t \in \{1, \dots, T_{\text{cal}}\}$, where typically $T_{\text{cal}} = 12$ months.
2. **Phase II Prospective Monitoring Period:** $t \in \{T_{\text{cal}} + 1, \dots, T_{\text{cal}} + T_{\text{mon}}\}$, where typically $T_{\text{mon}} = 24$ months.

---

### 3.2 Phase I Parameter Estimation
Let the historical calibration record for laboratory $i$ be denoted by $H_i = \{(n_{it}, r_{it})\}_{t=1}^{T_{\text{cal}}}$.

The total calibration sample size and total resistant count are:
$$N_{\text{cal},i} = \sum_{t=1}^{T_{\text{cal}}} n_{it}, \quad R_{\text{cal},i} = \sum_{t=1}^{T_{\text{cal}}} r_{it}$$

The empirical pooled baseline resistance proportion is calculated as:
$$\tilde{p}_{0,i} = \frac{R_{\text{cal},i}}{N_{\text{cal},i}} = \frac{\sum_{t=1}^{T_{\text{cal}}} r_{it}}{\sum_{t=1}^{T_{\text{cal}}} n_{it}}$$

To prevent mathematical singularities ($\ln(0)$) in subsequent log-likelihood ratio evaluations, the baseline proportion is clamped to a robust operating interval $[\epsilon, 1 - \epsilon]$ with $\epsilon = 0.001$:
$$\hat{p}_{0,i} = \min\left(1 - \epsilon, \max\left(\epsilon, \tilde{p}_{0,i}\right)\right)$$

---

### 3.3 Phase II Sequential Binomial CUSUM Detector
For laboratory $i$, the in-control hypothesis $H_0$ and out-of-control alternative hypothesis $H_1$ are specified as:
$$H_0: p_{it} = \hat{p}_{0,i} \quad \text{vs} \quad H_1: p_{it} = p_{1,i}$$
where the target out-of-control proportion incorporates a designated minimum detectable shift $\delta > 0$ (default $\delta = 0.10$):
$$p_{1,i} = \min\left(1.0 - \epsilon, \hat{p}_{0,i} + \delta\right)$$

At each prospective month $t > T_{\text{cal}}$ with $n_{it} > 0$, the sequential log-likelihood ratio (LLR) increment $Z_{it}$ is:
$$Z_{it} = \ln\left[\frac{\binom{n_{it}}{r_{it}} p_{1,i}^{r_{it}} (1 - p_{1,i})^{n_{it} - r_{it}}}{\binom{n_{it}}{r_{it}} \hat{p}_{0,i}^{r_{it}} (1 - \hat{p}_{0,i})^{n_{it} - r_{it}}}\right] = r_{it} \ln\left(\frac{p_{1,i}}{\hat{p}_{0,i}}\right) + (n_{it} - r_{it})\ln\left(\frac{1 - p_{1,i}}{1 - \hat{p}_{0,i}}\right)$$

If $n_{it} = 0$ (a missing observation interval), $Z_{it} = 0$, preserving the accumulator state without penalty.

The tabular binomial CUSUM accumulator $S_{it}$ updates recursively:
$$S_{i, T_{\text{cal}}} = 0$$
$$S_{it} = \max\left(0, S_{i, t-1} + Z_{it}\right), \quad t = T_{\text{cal}} + 1, \dots, T_{\text{cal}} + T_{\text{mon}}$$

An alert is declared at the first time step $\tau_i$ where the decision statistic reaches or exceeds the threshold $h > 0$ (default $h = 8.0$):
$$\tau_i = \inf\left\{t > T_{\text{cal}} : S_{it} \ge h\right\}$$
If $S_{it} < h$ for all $t \in (T_{\text{cal}}, T_{\text{cal}} + T_{\text{mon}}]$, no alarm is signaled ($\tau_i = \infty$).

---

### 3.4 Phase I Baseline Integrity Gating

Before Phase II CUSUM monitoring is permitted, the calibration sequence $H_i$ is evaluated by the baseline integrity decision function:
$$\Gamma(H_i) \in \{\text{ACCEPTED}, \text{REVIEW}, \text{REJECTED}\}$$

The decision function evaluates three formal statistical screening tests:

#### 1. Volume and Sufficiency Screen
Let $T_{\text{valid},i} = \sum_{t=1}^{T_{\text{cal}}} \mathbb{I}(n_{it} > 0)$.
The baseline fails volume screening if:
$$N_{\text{cal},i} < N_{\min} \quad \text{or} \quad T_{\text{valid},i} < T_{\min}$$
where $N_{\min} = 100$ isolates and $T_{\min} = 6$ reporting months.

#### 2. Likelihood-Ratio Changepoint Screen
To detect an unknown single step-change within the calibration window, let $k \in \{2, \dots, T_{\text{cal}} - 2\}$ denote a candidate split point. The calibration window is divided into two segments: $t \in [1, k]$ and $t \in [k+1, T_{\text{cal}}]$.

Under the null hypothesis $H_0^{\text{cp}}$ of constant baseline proportion:
$$\ln L_0 = R_{\text{cal}} \ln \hat{p}_0 + (N_{\text{cal}} - R_{\text{cal}}) \ln(1 - \hat{p}_0)$$

Under the alternative hypothesis $H_1^{\text{cp}}(k)$ of a step-change at month $k$:
$$\ln L_1(k) = \sum_{j \in \{A, B\}} \left[ R_j \ln \hat{p}_j + (N_j - R_j) \ln(1 - \hat{p}_j) \right]$$
where segment $A$ covers $t \le k$ and segment $B$ covers $t > k$.

The profile generalized likelihood ratio test statistic is:
$$\Lambda_i = 2 \max_{k \in \{2, \dots, T_{\text{cal}}-2\}} \left[ \ln L_1(k) - \ln L_0 \right]$$
Under the Davies (1987) supremum distribution, a step-change is flagged if $\Lambda_i > c_{\alpha}$ (calibrated to nominal $\alpha = 0.05$).

#### 3. Logistic Trend Screen
To detect a monotonic drift across calibration months, a logistic regression model is fitted:
$$\text{logit}(p_{it}) = \beta_0 + \beta_1 \cdot t, \quad t \in \{1, \dots, T_{\text{cal}}\}$$
Under the null hypothesis $H_0^{\text{trend}}: \beta_1 = 0$, the Wald test evaluates whether the slope coefficient is statistically distinguishable from zero at $\alpha_{\text{trend}} = 0.05$.

#### Gate Decision Rules
- If $N_{\text{cal},i} < 100$ or $T_{\text{valid},i} < 6 \implies \Gamma(H_i) = \text{REJECTED}$.
- If $\Lambda_i$ indicates a changepoint with $p < 0.01$ OR $|\beta_1|$ indicates a severe trend with $p < 0.01 \implies \Gamma(H_i) = \text{REJECTED}$.
- If $0.01 \le p < 0.05$ for either changepoint or trend $\implies \Gamma(H_i) = \text{REVIEW}$.
- If all screens pass with $p \ge 0.05 \implies \Gamma(H_i) = \text{ACCEPTED}$.

---

### 3.5 Surveillance Evaluation Metrics

Let $\mathcal{I}_{\text{shift}} \subset \{1, \dots, M\}$ denote the set of facilities where a true biological shift was introduced at time $t_{\text{shift}, i} > T_{\text{cal}}$. Let $\mathcal{I}_{\text{null}} \subset \{1, \dots, M\}$ denote facilities maintaining stationary in-control baselines.

1. **Monitoring Coverage ($C$):**
   $$C = \frac{|\{i : \Gamma(H_i) = \text{ACCEPTED}\}|}{M}$$
2. **Conditional Sensitivity ($S_{\text{cond}}$):**
   $$S_{\text{cond}} = \frac{|\{i \in \mathcal{I}_{\text{shift}} : \Gamma(H_i) = \text{ACCEPTED} \land \tau_i < \infty\}|}{|\{i \in \mathcal{I}_{\text{shift}} : \Gamma(H_i) = \text{ACCEPTED}\}|}$$
3. **Overall Sensitivity ($S_{\text{overall}}$):**
   $$S_{\text{overall}} = \frac{|\{i \in \mathcal{I}_{\text{shift}} : \Gamma(H_i) = \text{ACCEPTED} \land \tau_i < \infty\}|}{|\mathcal{I}_{\text{shift}}|}$$
4. **Mean Detection Delay ($\bar{D}$):**
   $$\bar{D} = \frac{1}{|\mathcal{D}|} \sum_{i \in \mathcal{D}} (\tau_i - t_{\text{shift}, i}), \quad \mathcal{D} = \{i \in \mathcal{I}_{\text{shift}} : \Gamma(H_i) = \text{ACCEPTED} \land \tau_i \ge t_{\text{shift}, i}\}$$
5. **In-Control False Alarm Rate ($\text{FAR}_0$):**
   $$\text{FAR}_0 = \frac{|\{i \in \mathcal{I}_{\text{null}} : \Gamma(H_i) = \text{ACCEPTED} \land \tau_i \le T_{\text{cal}} + T_{\text{mon}}\}|}{|\{i \in \mathcal{I}_{\text{null}} : \Gamma(H_i) = \text{ACCEPTED}\}|}$$

---

## 4. Evidentiary Foundations

The problem formulation stated above is grounded directly in the dual empirical and synthetic evidence generated across Milestones 1–7 of this research project.

### 4.1 Synthetic Experimental Evidence (Milestones 1–6)
Across a comprehensive 15-scenario benchmark spanning 33,000 simulated laboratory sequences (Milestone 6: `experiments/results/milestone_6/scenario_summary.csv`):
- **Fixed Threshold Failure:** In Scenario 12 (Heterogeneous Baselines), fixed thresholding exhibited a **34.62% observation-level false-alarm rate** on in-control streams and 0.853 episodes per lab. In Scenario 4 (Small Shift, $\Delta=+0.05$), fixed thresholding had only **44.33% sensitivity** (missing 52.33% of shifts), whereas CUSUM achieved **65.33% sensitivity** (65.62% conditional sensitivity in Gated CUSUM) with zero false alarms. On nominal abrupt shifts (Scenario 2), Gated CUSUM achieved **100.00% conditional sensitivity** (94.67% overall network sensitivity) with a median delay of **0.25 months**.
- **Baseline Contamination Masking:** In Milestone 4 stress testing, un-gated CUSUM sensitivity collapsed to **46.0%** under early calibration contamination. In Milestone 6 (Scenario 6), Unscreened CUSUM admitted 100% of contaminated streams, whereas Integrity-Gated CUSUM correctly identified the contamination, rejecting 100% of compromised streams (0.0% coverage) and preserving surveillance integrity.
- **Volume Volatility Resilience:** In Low Volume (Scenario 7, $\mu=30$) and High Variability (Scenario 14), the binomial likelihood formulation maintained robust conditional sensitivity (87.0% to 97.8%) and 0.00% false alarm rates, demonstrating that weighting increments by actual monthly isolate volume $n_{it}$ stabilizes sequential monitoring.

### 4.2 External Observational Reality (Milestone 7)
The necessity of baseline integrity screening was confirmed empirically during the metadata recovery audit of 7,219 NCBI Meropenem AST records (`asts (2).csv`):
- **Zero Verified Testing Facilities:** Exactly **0.00% (0 of 7,219)** of external records possessed verified AST-testing laboratory provenance. Submitting centers were non-testing sequencing repositories.
- **Reporting Bursts:** Observational feeds exhibited massive longitudinal clustering, with single-month submissions exceeding 2,000 isolates followed by extended periods of missing data.
- **Interpretive Discrepancies:** Isolates combined disparate CLSI and EUCAST guidelines, generating artificial step-changes in categorical resistance.
- **Conclusion:** Public repository AST data cannot be directly fed into prospective Phase II CUSUM algorithms without rigorous Phase I data quality gating.

---

## 5. Scope Boundaries, Non-Claims, and Formal Taxonomy

To prevent overstatement and maintain scientific documentation integrity, the boundaries of this research are explicitly delimited.

### 5.1 Formal Contribution Taxonomy

```
+----------------------------------------------------------------------------------------------------+
|                                    AMR SENTINEL TAXONOMY                                           |
+----------------------------------------------------------------------------------------------------+
| TIER A: Established Prior Art (Foundational - No Novelty Claimed)                                   |
|   - Sequential Cumulative Sum (CUSUM) formulation (Page, 1954)                                     |
|   - Sequential Probability Ratio Test (Wald, 1947)                                                  |
|   - SPC in Healthcare taxonomy: Phase I vs Phase II (Woodall, 2006)                                 |
|   - Fixed threshold alerting in public health monitoring                                           |
+----------------------------------------------------------------------------------------------------+
| TIER B: Adaptation & Pipeline Integration (Applied Engineering)                                    |
|   - Adapting counted binomial CUSUM to laboratory-level monthly resistance proportions              |
|   - Robust empirical pooled baseline estimation clamped to [0.001, 0.999]                           |
|   - Unified computational pipeline integrating Phase I changepoint & trend tests                   |
+----------------------------------------------------------------------------------------------------+
| TIER C: Methodological Contribution (Novel Scientific Value)                                       |
|   - Formal architectural decoupling of Baseline Eligibility Gating from Sequential Detection       |
|   - Establishing Monitoring Coverage Fraction (C) as co-primary performance metric with Sensitivity|
|   - 15-scenario comparative benchmark demonstrating signal masking under baseline contamination    |
+----------------------------------------------------------------------------------------------------+
| TIER D: Open Problems & Non-Claims (Strict Scope Limits)                                           |
|   - NO claim of prospective clinical validation in live hospital LIS/HIS                           |
|   - NO claim that external NCBI AST records validate laboratory CUSUM (0% lab provenance)          |
|   - NO claim of automated adaptive dynamic baseline tracking without Phase I recalibration         |
|   - NO claim of multivariate co-resistance CUSUM modeling                                          |
+----------------------------------------------------------------------------------------------------+
```

### 5.2 Explicit Negative Declarations (What AMR Sentinel Does NOT Claim)
1. **No Claim of Clinical Deployment:** AMR Sentinel has not been validated in a prospective clinical trial. All performance metrics ($S_{\text{cond}}, \bar{D}, \text{FAR}_0$) are derived from controlled synthetic simulations adhering to specified mathematical models.
2. **No Claim of Laboratory Validation via NCBI Data:** The 7,219 NCBI AST records analyzed in Milestone 7 do **not** validate laboratory-specific CUSUM performance. As established in Milestone 7.2, external public data lack verified testing laboratory identifiers and are suitable only for descriptive regional epidemiology.
3. **No Claim of General Superiority on Ineligible Streams:** When a facility baseline is contaminated or sparse, AMR Sentinel does not magically "fix" the data; rather, it **refuses to monitor** the facility (`REJECTED`), appropriately preventing false-alarm saturation at the cost of reduced network coverage.

---

## 6. References

The full bibliographic details for all citations in this document are preserved in:  
[`experiments/results/milestone_8/references.bib`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/references.bib).

