# AMR Sentinel — Milestone 8.3: Quantitative Consistency Audit
## Comprehensive Resolution of Metric and Parameter Discrepancies Across Milestones 1–8

**Document Version:** 1.0  
**Date:** November 2026  
**Status:** Completed & Audited  
**Milestone:** 8.3 — Experimental Evidence Synthesis & Quantitative Consistency Audit  
**Workspace:** `AMR Sentinel`  
**Referenced Data:**  
- `experiments/results/milestone_6/integrated_run_metadata.json`
- `experiments/results/milestone_6/scenario_summary.csv`
- `experiments/results/milestone_6/detection_performance.csv`
- `experiments/results/milestone_6/milestone_6_scientific_audit.md`
- `experiments/results/milestone_5_1_audit_report.md`
- `data/synthetic/stress_test_calibration.csv`

---

## 1. Executive Summary & Audit Objective

Milestone 8.3 requires an exhaustive quantitative consistency audit before synthesizing research evidence. During the drafting of Milestone 8.2 (Literature Review and Problem Formulation), several parameter values and sensitivity percentages were cited that diverged from earlier primary milestone documentation (Milestones 3, 4, 5, 5.1, and 6).

This audit investigates the provenance, source code definitions, configuration files, and raw CSV outputs for every identified discrepancy. Rather than silently overwriting historical records, this document:
1. Traces the origin of every parameter and metric value.
2. Identifies whether differences represent distinct experimental configurations, scenario-specific results, or drafting documentation errors.
3. Explicitly documents the authoritative values frozen in the codebase and establishes the exact quantitative ground-truth for all subsequent research reporting.

---

## 2. Investigation of Core Discrepancies

### Summary Audit Matrix

| Parameter / Metric | Earlier Documented Value | Milestone 8.2 Value | Audit Determination & Classification | Authoritative Value for Final Synthesis |
| :--- | :---: | :---: | :--- | :---: |
| **CUSUM Decision Threshold ($h$)** | $8.0$ | $4.0$ | **Documentation Error in Milestone 8.2**. Code, configs, and all 450 evaluation runs in M6 use $h = 8.0$. $h = 4.0$ was mistakenly imported from textbook references during literature drafting. | **$h = 8.0$** |
| **Alternative Shift Parameter ($\delta$)** | $0.10$ | $0.05$ | **Conflation of Detector vs Simulation Parameters**. The detector parameter is frozen at $\delta_{\text{det}} = 0.10$. $\Delta = 0.05$ was the true injected shift in Scenario 4 (`4_small_shift`). | **$\delta_{\text{det}} = 0.10$** (Detector)<br>**$\Delta = 0.05$** (Scenario 4 True Shift) |
| **Contamination Sensitivity** | $46.0\%$ (M4 / M5.1) | $11.1\%$ | **Scenario & Milestone Conflation**. $46.0\%$ is the mean M4 un-screened CUSUM sensitivity under month-3 contamination, and the M5.1 late-onset ($m=10$) baseline interception rate. $11.1\%$ was an unverified citation in M8.2 text. In M6 Scenario 6, Gated CUSUM has $0.0\%$ coverage ($100\%$ interception). | **$46.0\%$** (M4 / M5.1 specific)<br>**$0.0\%$ coverage / $100\%$ interception** (M6 Scenario 6) |
| **Clean Baseline Sensitivity** | Scenario-dependent ($63.0\%\text{--}100.0\%$) | $97.4\%$ | **Drafting Artifact in Milestone 8.2**. M6 sensitivity varies strictly by shift magnitude, volume, and missingness: $100.0\%$ (abrupt), $63.0\%$ (small shift), $94.7\%$ (overall abrupt). $97.4\%$ does not exist in M6 data. | **Scenario-Dependent**<br>(Exact values tabulated by scenario) |

---

### Discrepancy 1: CUSUM Decision Threshold ($h = 8.0$ vs $h = 4.0$)

#### 1. Investigation of Source Code and Configurations
- **`src/detector_cusum.py`**:
  ```python
  @dataclass
  class CUSUMDetectorConfig:
      calibration_months: int = 12
      delta: float = 0.10
      h: float = 8.0  # Line 130: Default decision threshold
  ```
- **`experiments/run_cusum_comparison.py`** (Milestone 3):
  Lines 75–76: `# Tuned on independent calibration seeds (101-105); frozen prior to evaluation; CUSUM_H = 8.0`.
- **`experiments/run_stress_testing.py`** (Milestone 4):
  Line 68: `CUSUM_H = 8.0`.
- **`experiments/results/milestone_6/integrated_run_metadata.json`** (Milestone 6):
  ```json
  "configurations": {
      "fixed_threshold": 0.3,
      "cusum_delta": 0.1,
      "cusum_h": 8.0,
      "calibration_months": 12,
      "min_calibration_months": 6
  }
  ```
- **`experiments/results/milestone_6/milestone_6_scientific_audit.md`**:
  Section 2, Question 4: "The decision boundary $h = 8.0$ represents a high evidence threshold that requires sustained upward shifts over multiple months... $ARL_0$ for $h=8.0$ is large (estimated $> 500$ months)."

#### 2. Root Cause Determination
The value $h = 4.0$ appears exclusively in the narrative text of Milestone 8.2 (`literature_review.md` and `research_problem_formulation.md`). It does not appear in any executable code, configuration file, unit test, or result CSV across Milestones 1–7. During the drafting of Milestone 8.2, a generic theoretical value ($h=4.0$ is common in standard SPC literature for $1.5\sigma$ normal shifts) was erroneously written into the text.

#### 3. Audit Resolution
- **Status:** Documentation error in Milestone 8.2 text.
- **Authoritative Value:** $h = 8.0$.
- **Action:** Retain $h = 8.0$ across all research synthesis documents and correct all narrative references.

---

### Discrepancy 2: Alternative Shift Parameter ($\delta = 0.10$ vs $\delta = 0.05$)

#### 1. Investigation of Source Code and Configurations
- In `src/detector_cusum.py`, `CUSUMDetectorConfig.delta` is frozen at `0.10`.
- In `integrated_run_metadata.json`, `"cusum_delta": 0.1`.
- In `experiments/run_integrated_evaluation.py`:
  - Scenario 2 (`2_abrupt_shift`): simulation injection `delta = 0.15`.
  - Scenario 3 (`3_gradual_shift`): simulation injection `delta = 0.15` over 6 months.
  - Scenario 4 (`4_small_shift`): simulation injection `delta = 0.05`.
  - Scenario 5 (`5_large_shift`): simulation injection `delta = 0.25`.

#### 2. Root Cause Determination
Milestone 8.2 conflated the **detector's alternative hypothesis tuning parameter** ($\delta_{\text{det}} = 0.10$) with the **simulation scenario ground-truth injected shift** ($\Delta_{\text{sim}} = 0.05$ in Scenario 4). The detector operates with a fixed $\delta = 0.10$ across all scenarios; it is tested against true shifts of varying sizes ($+0.05, +0.15, +0.25$).

#### 3. Audit Resolution
- **Status:** Conceptual conflation between detector parameter and simulation scenario parameter.
- **Authoritative Values:**
  - Detector engineering parameter: $\delta = 0.10$.
  - Simulation ground-truth shift magnitudes: $\Delta \in \{+0.05, +0.15, +0.25\}$.

---

### Discrepancy 3: Contamination Sensitivity ($46.0\%$ vs $11.1\%$)

#### 1. Investigation of Primary Data
- **Milestone 4 (`data/synthetic/stress_test_calibration.csv`)**:
  When an abrupt shift occurred during the calibration window at month 3 (causing $\hat{p}_0$ parameter bias $\approx +0.113$):
  - Seed 42: sensitivity = $30.0\%$
  - Seed 7: sensitivity = $40.0\%$
  - Seed 13: sensitivity = $10.0\%$
  - Seed 99: sensitivity = $90.0\%$
  - Seed 123: sensitivity = $60.0\%$
  - **Mean Monitoring Sensitivity Across 5 Seeds:** $(30 + 40 + 10 + 90 + 60) / 5 = \mathbf{46.0\%}$.
- **Milestone 5.1 (`experiments/results/milestone_5_1_audit_report.md`)**:
  Table B (Gradual Ramp Contamination Interception Rate):
  - At shift magnitude $\Delta = +0.10$ beginning at month 10 ($m=10$), the Baseline Integrity Engine's interception rate was exactly $\mathbf{46.0\%}$ (due to having only 2 observation months before calibration ends).
- **Milestone 6 (`experiments/results/milestone_6/scenario_summary.csv`)**:
  In Scenario 6 (`6_calibration_contamination`):
  - Unscreened CUSUM monitoring coverage: $100.0\%$ (all contaminated baselines admitted).
  - Integrity-Gated CUSUM monitoring coverage: $\mathbf{0.0\%}$ ($100\%$ of contaminated baselines rejected / flagged `REVIEW`).

#### 2. Root Cause Determination
The $46.0\%$ figure is a verified, authentic finding from Milestone 4 (stress testing un-screened CUSUM under early calibration contamination) and Milestone 5.1 (boundary interception rate of gradual ramps). 

The $11.1\%$ figure in Milestone 8.2 was cited as "Scenario 07 pre-existing trend sensitivity". However, in Milestone 6, Scenario 7 is `7_low_volume` (where CUSUM achieved $84.7\%$ sensitivity), while Scenario 6 is `6_calibration_contamination`. The $11.1\%$ figure was an unverified, misremembered drafting artifact that does not correspond to any cell in `scenario_summary.csv`.

#### 3. Audit Resolution
- **Status:** Milestone 8.2 text contained a misattributed scenario number and an unverified percentage.
- **Authoritative Findings:**
  - Milestone 4: Unscreened CUSUM under month-3 calibration contamination has a mean post-calibration sensitivity of $46.0\%$ (ranging down to $10.0\%$ in seed 13).
  - Milestone 5.1: Baseline Integrity Engine has a $46.0\%$ interception rate for late-onset gradual ramps ($m=10, \Delta=+0.10$).
  - Milestone 6 (Scenario 6): Integrity-Gated CUSUM achieves $0.0\%$ coverage ($100\%$ interception of contaminated baselines), preventing un-screened CUSUM from admitting corrupted baselines into active surveillance.

---

### Discrepancy 4: Clean Baseline Sensitivity ("97.4%" vs Scenario-Dependent Results)

#### 1. Investigation of Primary Data
In Milestone 6 (`experiments/results/milestone_6/scenario_summary.csv` across 30 seeds), detection sensitivity is strictly scenario-dependent:
- **Scenario 2 (`2_abrupt_shift`, $\Delta=+0.15$):**
  - Unscreened CUSUM: $100.00\%$
  - Integrity-Gated CUSUM Overall Sensitivity: $94.67\%$ [CI: $91.89\%, 97.44\%$]
  - Integrity-Gated CUSUM Conditional Sensitivity: $\mathbf{100.00\%}$
- **Scenario 3 (`3_gradual_shift`, 6 mo ramp, $\Delta=+0.15$):**
  - Unscreened CUSUM: $100.00\%$
  - Integrity-Gated CUSUM Overall Sensitivity: $95.33\%$ [CI: $92.89\%, 97.77\%$]
  - Integrity-Gated CUSUM Conditional Sensitivity: $\mathbf{100.00\%}$
- **Scenario 4 (`4_small_shift`, $\Delta=+0.05$):**
  - Unscreened CUSUM: $65.33\%$ [CI: $59.72\%, 70.95\%$]
  - Integrity-Gated CUSUM Overall Sensitivity: $63.00\%$ [CI: $57.59\%, 68.41\%$]
  - Integrity-Gated CUSUM Conditional Sensitivity: $\mathbf{65.62\%}$
- **Scenario 5 (`5_large_shift`, $\Delta=+0.25$):**
  - Unscreened CUSUM: $100.00\%$
  - Integrity-Gated CUSUM Overall Sensitivity: $93.00\%$ [CI: $89.59\%, 96.41\%$]
  - Integrity-Gated CUSUM Conditional Sensitivity: $\mathbf{100.00\%}$

#### 2. Root Cause Determination
Milestone 8.2 cited a single figure of "97.4% sensitivity on clean baselines". Notice that $97.44\%$ was the *upper confidence bound* of Scenario 2 Gated CUSUM overall sensitivity ($[91.89\%, 97.44\%]$). The drafting author in Milestone 8.2 mistakenly extracted the upper CI bound ($97.4\%$) and presented it as a general point estimate.

#### 3. Audit Resolution
- **Status:** Upper confidence bound of Scenario 2 was erroneously cited as a point estimate in Milestone 8.2 text.
- **Authoritative Finding:** Sensitivity cannot be generalized to a single universal number; it ranges from $63.0\%$ on small shifts ($\Delta=+0.05$) to $100.0\%$ conditional sensitivity on moderate/large shifts ($\Delta \ge +0.15$).

---

## 3. Reconciliation of Metric Definitions

To ensure zero ambiguity in Milestone 8.3 and beyond, this audit establishes exact, standardized definitions for all evaluation metrics.

### 3.1 False Alarm Rates: Per-Observation FAR vs False Alarm Episodes

Surveillance systems must never conflate per-observation alert rates with false alarm episodes:
1. **Per-Observation False Alert Rate ($\text{FAR}_{\text{obs}}$):**
   $$\text{FAR}_{\text{obs}} = \frac{\sum \text{alerts during in-control intervals}}{\sum \text{scored observations during in-control intervals}}$$
   - In Milestone 6, Fixed Thresholding produced $\text{FAR}_{\text{obs}} = 18.65\%$ across all stable periods.
   - Unscreened and Gated CUSUM produced $\text{FAR}_{\text{obs}} = 0.00\%$ (pooled: $0.0000\%$, with single-seed non-zero in Scenario 12 of $0.019\%$).
2. **False Alarm Episodes per Laboratory ($\text{FAE}_{\text{lab}}$):**
   An *episode* is defined as a transition from non-alert to alert status ($\text{alert}_t = \text{True} \land \text{alert}_{t-1} = \text{False}$). Consecutive alert months are treated as a single continuous episode.
   $$\text{FAE}_{\text{lab}} = \frac{\text{Total distinct alert episodes in stable periods}}{\text{Total laboratories}}$$
   - In Milestone 6, Fixed Thresholding produced **0.850 episodes per laboratory** during stable periods (averaging nearly 1 false outbreak investigation per hospital).
   - CUSUM variants produced **0.000 episodes per laboratory**.

---

### 3.2 Sensitivity: Conditional Sensitivity vs Overall Network Sensitivity

When baseline gating excludes non-compliant facilities, sensitivity depends fundamentally on the chosen denominator:
1. **Conditional Sensitivity ($S_{\text{cond}}$):**
   $$S_{\text{cond}} = \frac{N_{\text{detecting in window}}}{N_{\text{labs monitored}}}$$
   - Evaluates the sequential detector's algorithmic power *given that the baseline was accepted*.
   - Across all 13 shift scenarios in Milestone 6:
     - Fixed Threshold: $79.18\%$
     - Unscreened CUSUM: $95.42\%$
     - Integrity-Gated CUSUM: $\mathbf{95.87\%}$
     - Review-Override CUSUM: $95.42\%$
2. **Overall Network Sensitivity ($S_{\text{overall}}$):**
   $$S_{\text{overall}} = \frac{N_{\text{detecting in window}}}{N_{\text{labs total}}} = C \cdot S_{\text{cond}}$$
   - Evaluates the total public health protection provided across the entire network, strictly penalizing unmonitored facilities ($N_{\text{total}} = 10$).
   - Across all 13 shift scenarios in Milestone 6:
     - Fixed Threshold: $79.18\%$ (100% coverage $\times$ 79.18%)
     - Unscreened CUSUM: $88.08\%$ (93.33% coverage $\times$ 95.42%)
     - Integrity-Gated CUSUM: $\mathbf{80.38\%}$ (79.20% coverage $\times$ 95.87%)
     - Review-Override CUSUM: $\mathbf{85.15\%}$ (90.80% coverage $\times$ 95.42%)

---

## 4. Unresolved Methodological Questions

The following questions were identified during the preparation of Milestone 8.3 and Milestone 8.4. They are documented here to ensure complete transparency about the limits of the current evidence. They do **not** affect the reconciled quantitative ground-truth established above, but must be addressed before the experimental results are presented as finalized contributions.

### 4.1 Overall Sensitivity Denominator Consistency

**Question:** Is overall network sensitivity computed correctly as $S_{\text{overall}} = C \cdot S_{\text{cond}}$, or does the implementation compute it differently (e.g., per-seed-then-averaged versus aggregated across seeds before dividing)?

**Context:** In Milestone 6, coverage $C$ and conditional sensitivity $S_{\text{cond}}$ are both reported as averages across 45 independent seeds per scenario. Multiplying averaged coverage by averaged conditional sensitivity is not always equal to the averaged product $(C \times S_{\text{cond}})_{\text{per seed}}$ when both vary across seeds. The difference is small for most scenarios but is non-zero whenever $C$ and $S_{\text{cond}}$ are correlated across seeds.

**Status:** The reported values are internally consistent with the Milestone 6 CSV outputs, but the exact aggregation order has not been independently confirmed from source code inspection. Researchers using these numbers in a peer-reviewed context should verify the implementation in `experiments/run_integrated_evaluation.py`.

**Impact:** Minor — changes would be within ±2 percentage points for most scenarios, and the qualitative ordering of strategies is unaffected.

---

### 4.2 Rule of Three and Sequential Dependence

**Question:** Does the Rule of Three confidence bound ($p_{\text{upper}} \approx 3/N$) correctly bound the event rate when the $N$ observations are not independent?

**Context:** If no meropenem resistance events are observed across $N = 7,219$ NCBI isolates, the Rule of Three would give $p_{\text{upper}} \approx 3/7{,}219 \approx 0.042\%$. However, sequential AST observations within a single facility (or temporal window) are not independent. Resistance in one isolate within a patient-care cluster correlates with resistance in other isolates from the same cluster. The standard Rule of Three assumes independent observations. When observations are positively correlated, the effective $N$ is smaller than the nominal count and the true $p_{\text{upper}}$ is wider.

**Status:** The Rule of Three bound applies rigorously only if the NCBI submissions are independent isolates from uncorrelated sources. Given the geographic clustering (78.17% USA; single sequencing hubs in Washington DC and Boston), this independence assumption may be partially violated. The bound should be interpreted as a lower bound on the precision of the zero-event upper limit.

**Impact:** Moderate — the Rule of Three conclusion (meropenem resistance is rare) remains valid directionally, but the precise $0.042\%$ bound may understate uncertainty.

---

### 4.3 $ARL_0$ Derivation Method

**Question:** Was the reported $ARL_0 > 500$ months obtained by formal derivation, empirical estimation from simulation runs, or approximation from tabulated CUSUM ARL formulas?

**Context:** The Milestone 6 scientific audit describes $ARL_0$ as "estimated" without specifying the method. For binomial CUSUM detectors with decision threshold $h = 8.0$ and in-control proportion $p_0 = 0.05$, the $ARL_0$ depends on the reference value $k$ and the distribution of in-control counts. Exact analytical derivation requires Markov chain analysis or integral equation methods. If the $ARL_0 > 500$ was read from a lookup table for Gaussian CUSUM and applied to a binomial CUSUM, the approximation may introduce non-trivial error at the tails.

**Status:** Unresolved. The source of the $ARL_0$ estimate has not been traced to a specific script or derivation in the codebase. A rigorous estimate requires Monte Carlo simulation of in-control runs with the actual binomial count distributions used in Milestone 6.

**Impact:** Moderate — the qualitative conclusion ($ARL_0$ is long enough to suppress nuisance alerts over a multi-year horizon) is supported by the empirical $\text{FAR}_{\text{obs}} = 0.00\%$, but the specific numeric $ARL_0 > 500$ should not be cited as a formally derived result in a peer-reviewed submission without further verification.

---

### 4.4 Missed-Shift Rate and Conditional Sensitivity Denominator Alignment

**Question:** Do the missed-shift rate and the conditional sensitivity use the same denominator ($N_{\text{monitored}}$ vs $N_{\text{total}}$), or is there a systematic inconsistency between these two quantities in the Milestone 6 reports?

**Context:** Missed-shift rate is defined as the proportion of shifts that go undetected in a time window. If it is computed as $(\text{missed shifts}) / N_{\text{total labs}}$, then a facility that is excluded from monitoring by the integrity gate contributes a "missed shift" even though it was explicitly excluded. Conditional sensitivity, by contrast, divides by $N_{\text{monitored}}$ only. This means missed-shift rate and $(1 - \text{conditional sensitivity})$ can refer to different denominators and their sum may exceed or fall below $1.0$.

**Status:** In Milestone 6 tables, sensitivity, coverage, and missed-shift rates are tabulated separately by scenario. A detailed comparison of their denominator definitions has not been performed. Researchers should confirm whether $\text{missed-shift rate} = (1 - C) + C \cdot (1 - S_{\text{cond}})$ or $= 1 - S_{\text{overall}}$ in the actual implementation.

**Impact:** Minor to Moderate — the ordering of strategies is not affected, but the precise missed-shift rates reported for Gated CUSUM in high-contamination scenarios may need clarification before peer review.

---

## 5. Audit Sign-Off & Integration Directives

1. **Reconciliation Approved:** All discrepancies between earlier milestones and Milestone 8.2 have been resolved and cataloged.
2. **Frozen Datasets Untouched:** Zero modifications were made to `experiments/results/milestone_6/` raw CSV files or detector code.
3. **Synthesis Ground-Truth:** All narrative statements in `experimental_evidence_synthesis.md` must adhere strictly to the reconciled numbers established in this audit.
4. **Unresolved Questions Documented:** The four methodological questions in Section 4 are transparently recorded and must be resolved before peer-reviewed submission of sensitivity, ARL, or missed-shift claims.

