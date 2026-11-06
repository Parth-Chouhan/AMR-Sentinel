# AMR Sentinel — Milestone 8.3: Experimental Evidence Synthesis
## Comprehensive Synthesis of Synthetic Benchmark Evaluations, Baseline Integrity Gating, and Surveillance Trade-Offs

**Document Version:** 1.0  
**Date:** November 2026  
**Status:** Completed  
**Milestone:** 8.3 — Experimental Evidence Synthesis & Quantitative Consistency Audit  
**Workspace:** `AMR Sentinel`  
**Referenced Deliverables:**  
- Consistency Audit: [`quantitative_consistency_audit.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/quantitative_consistency_audit.md)  
- Strategy Comparison: [`strategy_comparison_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/strategy_comparison_summary.csv)  
- Scenario Performance: [`scenario_performance_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/scenario_performance_summary.csv)  
- Literature Review: [`literature_review.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/literature_review.md)  
- Problem Formulation: [`research_problem_formulation.md`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/research_problem_formulation.md)  
- BibTeX References: [`references.bib`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/references.bib)

---

## 1. Executive Summary

Milestones 1 through 6 of the AMR Sentinel research initiative investigated whether sequential statistical change detection, combined with automated assessment of historical baseline integrity, provides a more reliable foundation for laboratory-specific antimicrobial resistance (AMR) surveillance than conventional fixed-threshold alerting.

This synthesis consolidates empirical evidence generated across **33,000 simulated laboratory sequences**, **450 paired end-to-end evaluation runs**, and **15 stress scenarios** evaluated over **30 independent evaluation seeds** (`[3000, ..., 3029]`).

### Core Quantitative Findings:
1. **Elimination of Stable False Alarms:** In genuinely stable, in-control periods (Scenario 1), Fixed-Threshold monitoring ($p \ge 0.30$) generated an observation-level false alert rate ($\text{FAR}_{\text{obs}}$) of **$17.42\%$** and **$1.477$ false-alarm episodes per laboratory**. In contrast, Binomial CUSUM ($\delta=0.10, h=8.0$) achieved **$0.00\%$ false alarms** across 7,200 active monitoring months (upper 95% confidence bound: $0.042\%$ via the Rule of Three).
2. **Superiority on Heterogeneous Baselines:** Under network baseline heterogeneity (Scenario 12, where facilities have diverse stationary baselines $p_0 \in [0.05, 0.40]$), Fixed-Threshold $\text{FAR}_{\text{obs}}$ surged to **$34.62\%$**, while CUSUM maintained $\text{FAR}_{\text{obs}} = \mathbf{0.02\%}$ and achieved **$100.00\%$ conditional sensitivity** (median delay: 0.45 months).
3. **Protection Against Baseline Contamination:** When historical calibration data were corrupted by an unrecognized shift (Scenario 6), Unscreened CUSUM admitted **$100.0\%$ of contaminated baselines**, severely biasing $\hat{p}_0$ and causing subsequent surveillance blindness. Integrity-Gated CUSUM intercepted **$100.0\%$ of contaminated streams**, admitting **$0.0\%$ to automated monitoring** (`REJECTED`/`REVIEW`), successfully safeguarding the surveillance engine against contaminated baselines.
4. **The Monitoring Coverage Trade-Off:** Safeguarding baselines requires sacrificing automated monitoring coverage. Across all 15 scenarios, Integrity-Gated CUSUM established an average monitoring coverage of **$79.20\%$** (excluding facilities with short history, high missingness, or contaminated calibration).
5. **Conditional vs Overall Sensitivity:** Among laboratories that successfully established valid baselines, Integrity-Gated CUSUM achieved a conditional sensitivity of **$95.87\%$** across 13 shift scenarios. When strictly evaluated across the entire network (treating unmonitored facilities as non-detecting), overall network sensitivity was **$80.38\%$**, closely matching the Fixed Threshold ($79.18\%$) while entirely eliminating the Fixed Threshold's $18.65\%$ false-alarm rate.
6. **Research Review Override (Strategy D):** An auditable epidemiological review override recovered monitoring for statistically ambiguous series (`REVIEW`), elevating network coverage to **$90.80\%$** and overall sensitivity to **$85.15\%$**, while strictly maintaining the exclusion of structurally corrupted data (`REJECTED`).

---

## 2. Experimental Architecture and Scenario Design

### 2.1 Benchmark Architecture & Seed Separation
To maintain strict scientific reproducibility and prevent data leakage:
- **Development Seeds:** `[42, 7, 13, 99, 123]` (Used in Milestones 1–5 for exploratory design; frozen).
- **Calibration Seeds:** `[101, 102, 103, 104, 105]` (Used in Milestone 3 to tune decision threshold $h=8.0$; frozen).
- **Final Evaluation Seeds:** `[3000, 3001, ..., 3029]` (**30 independent, disjoint seeds**).
- **Data Generation Engine:** SyntheticNegativeBinomial isolate generator ($N_{it} \sim \text{NegBinom}(\mu, \alpha)$) with Beta-distributed baseline probabilities ($p_{0,i} \sim \text{Beta}(\alpha, \beta)$).
- **Strict Input Isolation:** All detectors received only `lab_id`, `month`, `n_tested`, and `n_resistant`. True simulation parameters, change points, shift types, and scenario labels were strictly inaccessible during execution.
- **Strict Seed Pairing:** For every evaluation seed, all four surveillance strategies were evaluated on the **exact same in-memory dataset**, ensuring that performance differences reflect algorithmic mechanics rather than stochastic variance.

### 2.2 The 15 Benchmark Scenarios
The benchmark spans 15 stress conditions across 36 monthly intervals ($T_{\text{cal}} = 12$ months, $T_{\text{mon}} = 24$ months):

| Scenario ID | Name | Core Structural Condition | Primary Stress Factor |
| :--- | :--- | :--- | :--- |
| **01** | `1_stable` | Stationary resistance throughout 36 months | Null hypothesis / False alarm assessment |
| **02** | `2_abrupt_shift` | Clean baseline; abrupt step increase at $t=18$ ($\Delta=+0.15$) | Nominal change detection power |
| **03** | `3_gradual_shift` | Linear ramp increase over 6 months ($t=18$ to $24$, $\Delta=+0.15$) | Gradual outbreak detection latency |
| **04** | `4_small_shift` | Subtle step increase at $t=18$ ($\Delta=+0.05$) | Detection limit of small biological shifts |
| **05** | `5_large_shift` | Massive step increase at $t=18$ ($\Delta=+0.25$) | Rapid alerting under acute crisis |
| **06** | `6_calibration_contamination` | Step shift during calibration window ($t=6$, $\Delta=+0.15$) | Phase I baseline contamination & signal masking |
| **07** | `7_low_volume` | Low monthly testing volume ($\mu=30$ isolates/month) | Small-sample binomial variance & sparsity |
| **08** | `8_high_volume` | High monthly testing volume ($\mu=600$ isolates/month) | High-throughput tertiary hospital stability |
| **09** | `9_random_missing` | $25\%$ completely random missing months (MCAR) | Missing data resilience & temporal gaps |
| **10** | `10_systematic_missing` | Periodic reporting outages (3-month consecutive gaps) | Block missingness & pipeline recovery |
| **11** | `11_resistance_correlated_missing`| Non-random missingness (MNAR; missing during high resistance) | Selective reporting bias & informative censoring |
| **12** | `12_heterogeneous_baselines` | Wide inter-lab baseline spread ($p_0 \in [0.05, 0.40]$) | Multi-facility network baseline diversity |
| **13** | `13_insufficient_history` | Only 5 months of historical calibration ($T_{\text{cal}}=5 < 6$) | Hard data-quality failure & under-sampling |
| **14** | `14_high_variability` | Overdispersed monthly volume ($\text{Var}(N) \gg \mathbb{E}[N]$) | Extreme volume fluctuations & surges |
| **15** | `15_shift_onset_early` | Shift occurs immediately post-calibration ($t=12$, $\Delta=+0.15$) | Post-calibration boundary detection |

---

## 3. Fixed-Threshold Detector Evaluation (Milestones 2 & 6)

The Fixed-Threshold detector represents conventional hospital surveillance: declaring an alert whenever the observed empirical resistance proportion exceeds a static universal ceiling ($r_{it} / n_{it} \ge T$, with $T = 0.30$).

### 3.1 Systematic Failure Under Baseline Heterogeneity
The empirical evaluations in Milestones 2 and 6 conclusively demonstrate why fixed thresholding is mathematically incapable of reliable multi-facility surveillance:
1. **Permanent Alert Saturation in High-Prevalence Units:**
   In Scenario 12 (`12_heterogeneous_baselines`), laboratories with high in-control baselines ($p_0 > 0.30$) triggered continuous false alerts. Across stable periods in Scenario 12, the Fixed Threshold generated an observation-level false alert rate of **$34.62\%$** ($[28.2\%, 41.3\%]$) and **$0.853$ false alarm episodes per laboratory**. In specialized units (ICUs, burn wards) where baseline resistance is naturally elevated, fixed thresholds become permanently alarming, inducing total alert fatigue.
2. **Total Blindness in Low-Prevalence Units:**
   In community facilities where baseline resistance is low ($p_0 \approx 0.05$), a massive four-fold increase to $p_t = 0.20$ goes entirely undetected because $p_t < 0.30$.
3. **Extreme Vulnerability to Small Sample Sizes:**
   In Scenario 7 (`7_low_volume`, $\mu=30$ isolates/month), binomial sampling variance caused random single-month spikes to cross the $0.30$ threshold, elevating stable $\text{FAR}_{\text{obs}}$ to **$21.89\%$** and producing **$1.780$ false alarm episodes per laboratory**.
4. **Failure on Subtle Shifts:**
   In Scenario 4 (`4_small_shift`, $\Delta=+0.05$), the Fixed Threshold achieved only **$44.33\%$ sensitivity** and missed **$52.33\%$** of all genuine shifts.

### 3.2 Distinction Between Observation-Level FAR and False-Alert Episodes
A critical insight established in Milestone 6 is that **observation-level FAR** and **false-alarm episodes** measure distinct operational costs:
- An observation-level FAR of $18.65\%$ means nearly 1 in 5 monthly reports is flagged as an alert.
- However, because fixed-threshold alerts cluster across consecutive months in high-prevalence facilities, the number of distinct *episodes* (new alert onsets) was **0.850 per laboratory** across stable intervals. Each episode requires infection control review, microbiological audit, and clinical verification, imposing an unsustainable alert burden.

---

## 4. Binomial CUSUM Evaluation (Milestones 3, 4, & 6)

The laboratory-specific Binomial CUSUM change detector models monthly observations as $r_{it} \sim \text{Binomial}(n_{it}, p_{it})$. Historical calibration months ($t \in [0, 11]$) establish the facility-specific pooled baseline:
$$\hat{p}_{0,i} = \frac{\sum_{t=0}^{11} r_{it}}{\sum_{t=0}^{11} n_{it}} \quad \text{clamped to } [0.005, 0.995]$$
The sequential log-likelihood ratio (LLR) increment evaluates:
$$Z_{it} = r_{it} \ln\left(\frac{p_{1,i}}{\hat{p}_{0,i}}\right) + (n_{it} - r_{it}) \ln\left(\frac{1 - p_{1,i}}{1 - \hat{p}_{0,i}}\right), \quad p_{1,i} = \min(0.995, \hat{p}_{0,i} + 0.10)$$
Evidence accumulates as $S_{it} = \max(0, S_{i,t-1} + Z_{it})$, triggering an alert when $S_{it} \ge h = 8.0$.

### 4.1 Stable-Period In-Control Performance
Across all 30 evaluation seeds in Scenario 1 (`1_stable`), Binomial CUSUM produced **0 alerts across 7,200 active monitoring months**:
- Under $H_0: p = \hat{p}_0$, the expected increment is negative:
  $$\mathbb{E}_{\hat{p}_0}[Z_{it}] = - n_{it} \cdot D_{\text{KL}}(\hat{p}_{0,i} \parallel p_{1,i}) < 0$$
  For $n_{it} \approx 200$ and $\delta = 0.10$, $\mathbb{E}[Z_{it}] \approx -2.0$ to $-5.0$ per month.
- The decision boundary $h=8.0$ acts as a massive barrier against transient binomial sampling noise. An isolated spike (e.g., $r/n = 15/20$ in a single low-volume month) adds only $+1.5$ to $+2.5$ to the accumulator, resetting to zero in subsequent months without triggering an alarm.

### 4.2 Shift Detection Dynamics Across Scenarios
The sensitivity and latency of CUSUM are strictly scenario-dependent:
- **Abrupt Shift (Scenario 2, $\Delta=+0.15$):** Unscreened CUSUM achieved **$100.00\%$ sensitivity** with a median detection delay of **$0.25$ months** ($0.58$ mean months). The large positive increments ($Z_{it} \approx +8.0$ to $+12.0$ per month) cross $h=8.0$ in the very first post-shift observation.
- **Gradual Ramp (Scenario 3, 6-month ramp, $\Delta=+0.15$):** Unscreened CUSUM achieved **$100.00\%$ sensitivity**, but median delay increased to **$4.12$ months** ($4.28$ mean months). In gradual ramps, early increments are small or negative; evidence only accumulates once resistance has progressed past half-maximum.
- **Small Shift (Scenario 4, $\Delta=+0.05$):** Because the detector is tuned for $\delta=0.10$, a true shift of only $+0.05$ produces weak positive increments. Unscreened CUSUM sensitivity dropped to **$65.33\%$** (with a $24.67\%$ missed-shift rate) and a median delay of **$4.98$ months** ($5.80$ mean months). This represents the empirical detection limit for $h=8.0$ over a 12-month window.
- **Sample Volume Effects (Scenarios 7 & 8):**
  - In High Volume (Scenario 8, $\mu=600$), sensitivity was **$100.00\%$** with a median delay of **$0.00$ months** (instantaneous detection).
  - In Low Volume (Scenario 7, $\mu=30$), sensitivity dropped to **$84.67\%$** and median delay lengthened to **$4.52$ months**. Lower sample volume reduces the statistical information per month, requiring more months of evidence to cross $h=8.0$.
- **Missing Data Effects (Scenarios 9, 10, & 11):**
  - Random missingness ($25\%$ MCAR, Scenario 9) maintained **$100.00\%$ sensitivity** in Unscreened CUSUM with only a minor delay increase ($0.43$ months), proving that carrying forward $S_t = S_{t-1}$ safely preserves accumulated evidence across missing periods.

---

## 5. Baseline Integrity Evaluation (Milestones 5, 5.1, & 6)

The Baseline Integrity Engine evaluates Phase I historical data ($t \in [0, 11]$) before prospective surveillance is permitted, classifying baselines into three operational states:
1. **`ACCEPTED`:** Baselines with sufficient volume ($N_{\text{cal}} \ge 100, T_{\text{valid}} \ge 6$), no significant step-changes (LRT changepoint test $\Lambda \le c_{0.05}$), and no significant monotonic trend ($\beta_1$ Wald $p \ge 0.05$). Automated CUSUM surveillance is initiated.
2. **`REVIEW`:** Baselines with marginal statistical stability or boundary trends. Automated CUSUM is withheld pending human epidemiological review.
3. **`REJECTED`:** Hard data-quality failures (insufficient observations, $<6$ valid months, $<100$ total isolates, or severe non-stationarity). CUSUM initialization is strictly prohibited.

### 5.1 Interception of Contaminated Baselines
The central vulnerability of un-screened sequential detection is **Phase I baseline contamination**:
- In Milestone 4 (`stress_test_calibration.csv`), when an unrecognized shift occurred at month 3, $\hat{p}_0$ was inflated by $+0.113$. Post-calibration detection sensitivity collapsed to a mean of **$46.0\%$** (and $10.0\%$ in seed 13).
- In Milestone 6 (Scenario 6, `6_calibration_contamination`), Unscreened CUSUM permitted **$100.0\%$ of contaminated facilities** to enter active surveillance.
- Integrity-Gated CUSUM intercepted **$100.0\%$ of contaminated baselines**, achieving **$0.0\%$ automated coverage**. By refusing to establish baselines on corrupted series, the engine completely prevented baseline-blindness.

### 5.2 False Review Rates and Monitoring Coverage
Under clean stationary conditions (Scenario 1), the Baseline Integrity Engine achieved an acceptance rate of **$96.00\%$** ($[93.98\%, 98.02\%]$) with a false review rate of **$4.00\%$**.
- In Scenario 2 (`2_abrupt_shift`), acceptance was **$94.67\%$** (review rate $5.33\%$).
- In high-volume settings (Scenario 8), acceptance was **$95.00\%$**.
- In high missingness ($25\%$ MCAR, Scenario 9), acceptance dropped to **$72.67\%$**, as missing months widened Wilson score intervals and triggered review flags.
- In short history ($T=5$ months, Scenario 13), rejection was **$100.00\%$** (`REJECTED`), appropriately barring under-sampled facilities.

### 5.3 Decoupling Baseline Qualification from Change Detection
A critical scientific principle demonstrated across Milestones 5 and 6 is that:
$$\text{Baseline Qualification} \neq \text{Outbreak Detection}$$
Flagging a baseline as `REVIEW` or `REJECTED` is **not** a detection of a resistance shift; it is an admission of **data ineligibility**. Conflating data quality rejections with surveillance detections destroys epidemiological accountability.

---

## 6. Four-Strategy Paired Comparison (Milestone 6)

Across all 450 paired dataset runs in Milestone 6, the four surveillance strategies were evaluated on identical observations.

### Table 1: Comprehensive Four-Strategy Comparison Summary

| Surveillance Strategy | Monitoring Coverage (%) | Observation FAR (%) | FA Episodes per Lab | Conditional Sensitivity (%) | Overall Sensitivity (%) | Missed Shift Rate (%) | Median Delay (Mo) | Mean Delay (Mo) | Alert Burden (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Strategy A: Fixed Threshold** | $100.00\%$ | $18.65\%$ | $0.850$ | $79.18\%$ | $79.18\%$ | $18.36\%$ | $0.65$ | $1.69$ | $55.71\%$ |
| **Strategy B: Unscreened CUSUM** | $93.33\%$ | $0.00\%$ | $0.000$ | $95.42\%$ | $88.08\%$ | $10.49\%$ | $1.39$ | $1.80$ | $62.81\%$ |
| **Strategy C: Integrity-Gated CUSUM**| $79.20\%$ | $0.00\%$ | $0.000$ | $\mathbf{95.87\%}$ | $\mathbf{80.38\%}$ | $18.26\%$ | $1.40$ | $1.80$ | $61.41\%$ |
| **Strategy D: Review-Override CUSUM**| $90.80\%$ | $0.00\%$ | $0.000$ | $95.42\%$ | $\mathbf{85.15\%}$ | $13.41\%$ | $1.40$ | $1.80$ | $62.57\%$ |

*Note: All values derived from [`strategy_comparison_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/strategy_comparison_summary.csv). FAR and episodes evaluated across all stable periods. Sensitivities, missed-shift rates, and delays evaluated across 13 shift scenarios ($N = 390$ paired runs per strategy).*

---

### 6.1 In-Depth Strategy Analysis

#### Strategy A (Fixed Threshold $p \ge 0.30$)
- **Strengths:** Universal monitoring coverage ($100.00\%$); instantaneous alerting on massive shifts that immediately cross $0.30$ (median delay $0.00$ months in Scenario 5).
- **Failure Modes:** Catastrophic false alarm burden ($\text{FAR}_{\text{obs}} = 18.65\%$, $0.850$ episodes/lab); complete failure on small shifts ($44.33\%$ sensitivity in Scenario 4); severe alert saturation in high-prevalence facilities ($34.62\%$ FAR in Scenario 12).

#### Strategy B (Unscreened CUSUM)
- **Strengths:** High conditional sensitivity ($95.42\%$); zero false alarms during stable periods ($0.00\%$); robust performance across missingness and high volume.
- **Fatal Flaw:** Zero protection against baseline contamination. In Scenario 6, it admitted $100\%$ of contaminated baselines, inflating $\hat{p}_0$ and inducing permanent baseline blindness.

#### Strategy C (Integrity-Gated CUSUM)
- **Strengths:** Highest conditional sensitivity among monitored laboratories ($\mathbf{95.87\%}$); absolute false alarm suppression ($\text{FAR}_{\text{obs}} = 0.00\%$); complete interception of contaminated baselines ($0.0\%$ admitted in Scenario 6).
- **Operational Cost:** Reduced automated monitoring coverage ($79.20\%$). Laboratories with insufficient volume or marginal stability are excluded from automated surveillance, reducing overall network sensitivity to $80.38\%$.

#### Strategy D (Review-Override CUSUM)
- **Strengths:** Re-admitted statistically ambiguous baselines (`REVIEW`) after hypothetical expert confirmation, recovering monitoring coverage to **$90.80\%$** and boosting overall sensitivity to **$85.15\%$**.
- **Crucial Safeguard:** Maintained strict exclusion of hard structural rejections (`REJECTED`, Scenario 13 coverage remained $0.0\%$).

---

## 7. Uncertainty and Statistical Interpretation

### 7.1 Independent Experimental Unit & Replication
In `src/integrated_evaluator.py`, uncertainty calculations strictly define the **independent simulation seed ($N=30$)** as the experimental unit of replication:
$$\bar{X} = \frac{1}{N} \sum_{s=1}^N X_s, \quad s^2 = \frac{1}{N-1} \sum_{s=1}^N (X_s - \bar{X})^2, \quad \text{SE} = \frac{s}{\sqrt{N}}$$
- The degrees of freedom correspond strictly to independent seeds ($df = 29$).
- The framework **strictly avoids pseudo-replication**: it does not treat the thousands of repeated monthly observations within a single simulation run as independent replicates.

### 7.2 Finite-Sample Interpretation of Zero Observed False Alarms
In stable periods, CUSUM produced 0 false alerts across 7,200 active monitoring months.
- **Statistical Fallacy to Avoid:** Zero observed false alarms does **not** prove that the underlying false alarm probability is zero ($\lim_{T \to \infty} P(\text{alert}) = 1$ for any cumulative test).
- **Rule of Three Bound:** With $n = 7,200$ in-control observations and zero events, the one-sided 95% upper confidence limit on the single-observation false alarm rate is:
  $$p_{\text{upper}} \approx \frac{3}{7,200} \approx 0.0417\%$$
- The Average Run Length ($ARL_0$) for $h=8.0$ is estimated to exceed 500 months, well beyond the 24-month monitoring horizon of this synthetic benchmark.

### 7.3 Multiplicity and Scenario Multiplicity
The benchmark evaluated 15 distinct scenarios across 4 strategies. While individual seed confidence intervals ($\pm 1.96 \cdot \text{SE}$) describe Monte Carlo sampling error within each scenario, comparing across 15 scenarios involves multiplicity. Scenario-specific findings (e.g., Scenario 4 small shift vs Scenario 7 low volume) must be interpreted as conditioned stress tests rather than simultaneous multi-hypothesis claims.

---

## 8. Research Interpretation: What Is Proven vs Unproven

To ensure scientific integrity, findings are categorized into three evidentiary classes:

### 8.1 Demonstrated (Supported Directly by Synthetic Experiments)
1. **Universal fixed thresholds fail under multi-facility baseline heterogeneity:** Static cut-offs generate unsustainable false-alarm saturation in high-prevalence facilities ($34.62\%$ FAR) and high missed-shift rates on subtle shifts ($52.33\%$).
2. **Laboratory-specific Binomial CUSUM eliminates stable false alarms:** CUSUM reduces stable $\text{FAR}_{\text{obs}}$ from $18.65\%$ to $0.00\%$ ($100\%$ reduction in false alert burden).
3. **Phase I baseline contamination blinds un-screened CUSUM:** Contaminated historical data inflate $\hat{p}_0$ and collapse post-calibration sensitivity (down to $46\%$ in M4).
4. **Baseline integrity screening reliably intercepts contaminated baselines:** Automated LRT changepoint and trend screening intercept $100\%$ of contaminated baselines (Scenario 6), preventing detector initialization on corrupted series.
5. **Surveillance sensitivity exhibits a direct trade-off with monitoring coverage:** Restricting monitoring to pristine baselines yields $95.87\%$ conditional sensitivity at the cost of $79.20\%$ automated coverage.

### 8.2 Observed Externally (Descriptive NCBI Findings from Milestone 7)
1. **Public repository AST records lack testing laboratory provenance:** Exactly $0.00\%$ of 7,219 NCBI Meropenem AST records possess verified diagnostic laboratory identifiers.
2. **Observational reporting exhibits extreme temporal bursts and standard divergence:** External public feeds contain multi-thousand isolate bursts, non-standard date precisions, and mixed CLSI/EUCAST interpretive standards.
3. **External public data cannot validate facility-level CUSUM:** Milestone 7 descriptive findings cannot be used to claim clinical validation of AMR Sentinel.

### 8.3 Not Demonstrated (Requiring Real Clinical Laboratory Data / Unproven)
1. **Real-world clinical efficacy:** AMR Sentinel has not been deployed in a live Hospital Information System (LIS/HIS). Real-world diagnostic delays, clinical intervention outcomes, and infection control compliance remain unproven.
2. **Multi-drug co-resistance dynamics:** The current framework monitors single bug-drug pairs; multivariate CUSUM for co-resistance clusters has not been implemented.
3. **Adaptive baselines without recalibration:** Tracking evolving endemic drift without a full Phase I reset remains an open statistical problem.

---

## 9. Research Implications and Methodological Roadmap

The experimental evidence synthesized in Milestone 8.3 establishes three primary methodological imperatives for modern AMR surveillance:

1. **Mandatory Reporting of Monitoring Coverage:**  
   Surveillance benchmarks must never report sensitivity in isolation. Stating that an algorithm achieved "95% sensitivity" without reporting monitoring coverage fraction ($C = 79.2\%$) creates a distorted impression of efficacy. Overall sensitivity ($S_{\text{overall}} = C \cdot S_{\text{cond}}$) must serve as the primary network benchmark.
2. **Two-Stage Surveillance Architecture:**  
   Surveillance pipelines must decouple Phase I data qualification from Phase II sequential detection. Attempting to compensate for corrupted baselines inside the detection statistic is mathematically unsound.
3. **Integration with Clinical LIS Rather Than Public Repositories:**  
   Future real-world validation requires direct integration with hospital Laboratory Information Systems (e.g., WHONET BacLink exports) where verified laboratory identifiers, consecutive monthly specimen volumes, and patient admission wards are preserved.

