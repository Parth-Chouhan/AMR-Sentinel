# AMR Sentinel — Milestone 8.6
## Statistical Validation Addendum: Formal Derivations, Code Tracing, and Denominator Reconciliation

**Document:** `experiments/results/milestone_8_6/statistical_validation_addendum.md`  
**Milestone:** 8.6 — Research Synthesis & Manuscript Preparation  
**Date:** November 2026  
**Status:** Completed & Validated  
**Referenced Source Code:**
- Evaluator Engine: [`src/integrated_evaluator.py`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/src/integrated_evaluator.py)
- CUSUM Detector: [`src/detector_cusum.py`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/src/detector_cusum.py)
- Baseline Integrity Gate: [`src/baseline_integrity.py`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/src/baseline_integrity.py)
- Benchmark Execution: [`experiments/run_integrated_evaluation.py`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/run_integrated_evaluation.py)
**Referenced Benchmark Data:**
- Integrated Run Metadata: [`experiments/results/milestone_6/integrated_run_metadata.json`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_6/integrated_run_metadata.json)
- Detection Performance: [`experiments/results/milestone_6/detection_performance.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_6/detection_performance.csv)
- Scenario Performance Summary: [`experiments/results/milestone_8/scenario_performance_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/scenario_performance_summary.csv)
- Strategy Comparison Summary: [`experiments/results/milestone_8/strategy_comparison_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/strategy_comparison_summary.csv)

---

## 1. Objective and Scope

This statistical addendum provides formal mathematical proofs, source-code line audits, and denominator reconciliations for four critical methodological questions identified during the AMR Sentinel evidence synthesis:
1. The mathematical relationship between **Overall Network Sensitivity**, **Monitoring Coverage Fraction**, and **Conditional Sensitivity**, including seed-level micro-averaging versus macro-averaging and edge-case handling.
2. The mathematical validity of the **Rule of Three** for bounding false-alarm probabilities under positive serial correlation and intra-laboratory clustering.
3. The empirical origin, mathematical status, and manuscript constraints regarding **In-Control Average Run Length ($\text{ARL}_0$)**.
4. The exact code-level derivation and denominator alignment of the **Missed-Shift Rate** relative to sensitivity metrics.

---

## 2. Overall Network Sensitivity vs Coverage and Conditional Sensitivity

### 2.1 Code-Level Implementation Audit
In `src/integrated_evaluator.py`, lines 400–450 define the evaluation metrics for a single simulation seed $k$ in scenario $s$ under strategy $\sigma$:

```python
# Lines 348-354: Monitoring coverage calculation
labs_monitored = 0
for lab in labs:
    lab_mon = mon_rows[mon_rows["lab_id"] == lab]
    if (lab_mon["disposition"] == DISP_SCORED).any():
        labs_monitored += 1
pct_labs_monitored = labs_monitored / float(n_labs_total) if n_labs_total > 0 else 0.0

# Lines 400-416: Shift detection counts and rates
for lab in labs:
    lab_post = all_scored[(all_scored["lab_id"] == lab) & (all_scored["month"] >= change_point)].sort_values("month")
    lab_alerts = lab_post[lab_post["alert"] == True]
    if not lab_alerts.empty:
        first_m = int(lab_alerts.iloc[0]["month"])
        labs_any_post += 1
        delays.append(float(first_m - change_point))
        if first_m < window_end:
            labs_in_window += 1

sens_window = labs_in_window / float(n_labs_total) if n_labs_total > 0 else 0.0
sens_any = labs_any_post / float(n_labs_total) if n_labs_total > 0 else 0.0
missed_rate = (n_labs_total - labs_any_post) / float(n_labs_total) if n_labs_total > 0 else 0.0
```

Notice the critical denominator:
- `sens_window` divides `labs_in_window` by `n_labs_total` ($N_{\text{total}} = 10$).
- Therefore, the variable stored in `detection_performance.csv` as `detection_sensitivity_in_window` is **by definition the seed-level Overall Network Sensitivity**:
  $$S_{\text{overall}, k} = \frac{N_{\text{detected\_in\_window}, k}}{N_{\text{total}}}$$

### 2.2 Mathematical Definition of Conditional Sensitivity
Conditional sensitivity evaluates detector efficacy *given that the facility was accepted for monitoring*:
$$S_{\text{cond}, k} = \begin{cases}
\dfrac{N_{\text{detected\_in\_window}, k}}{N_{\text{monitored}, k}} & \text{if } N_{\text{monitored}, k} > 0 \\
\text{undefined (NaN)} & \text{if } N_{\text{monitored}, k} = 0
\end{cases}$$

Since $N_{\text{monitored}, k} = N_{\text{total}} \cdot C_k$, we have for any seed where $N_{\text{monitored}, k} > 0$:
$$S_{\text{overall}, k} = \frac{N_{\text{detected\_in\_window}, k}}{N_{\text{total}}} = \frac{N_{\text{monitored}, k}}{N_{\text{total}}} \times \frac{N_{\text{detected\_in\_window}, k}}{N_{\text{monitored}, k}} = C_k \cdot S_{\text{cond}, k}$$

### 2.3 Micro-Averaging vs Macro-Averaging Across Seeds
When averaging across an ensemble of $K = 30$ independent evaluation seeds:

1. **Micro-Average (Mean of Seed-Level Products):**
   $$\bar{S}_{\text{overall}} = \frac{1}{K} \sum_{k=1}^K S_{\text{overall}, k} = \frac{1}{K} \sum_{k=1}^K \left( C_k \cdot S_{\text{cond}, k} \right)$$
   This is the value stored in the repository outputs and reported in Milestone 6 and 8.3 tables.

2. **Macro-Average (Product of Ensemble Means):**
   $$\Pi_{\text{macro}} = \bar{C} \times \bar{S}_{\text{cond}} = \left( \frac{1}{K}\sum_{k=1}^K C_k \right) \times \left( \frac{1}{K_{\text{valid}}}\sum_{k : C_k > 0} S_{\text{cond}, k} \right)$$

By the classical covariance identity:
$$\mathbb{E}[C \cdot S_{\text{cond}}] = \mathbb{E}[C] \cdot \mathbb{E}[S_{\text{cond}}] + \text{Cov}(C, S_{\text{cond}})$$

### 2.4 Empirical Verification Across Milestone 6 Benchmark Scenarios
Auditing the actual values across all 13 shift scenarios in `detection_performance.csv`:

| Scenario ID | Name | Mean Coverage ($\bar{C}$) | Mean Cond. Sens. ($\bar{S}_{\text{cond}}$) | Micro Overall Sens. ($\bar{S}_{\text{overall}}$) | Macro Product ($\bar{C} \times \bar{S}_{\text{cond}}$) | Discrepancy ($\bar{S}_{\text{overall}} - \Pi_{\text{macro}}$) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **02** | `2_abrupt_shift` | $94.67\%$ | $100.00\%$ | $94.67\%$ | $94.67\%$ | $+0.00\%$ |
| **03** | `3_gradual_shift` | $95.33\%$ | $100.00\%$ | $95.33\%$ | $95.33\%$ | $+0.00\%$ |
| **04** | `4_small_shift` | $96.00\%$ | $65.69\%$ | $63.00\%$ | $63.06\%$ | $-0.06\%$ |
| **05** | `5_large_shift` | $93.00\%$ | $100.00\%$ | $93.00\%$ | $93.00\%$ | $+0.00\%$ |
| **07** | `7_low_volume` | $92.33\%$ | $86.96\%$ | $80.33\%$ | $80.30\%$ | $+0.03\%$ |
| **08** | `8_high_volume` | $95.00\%$ | $100.00\%$ | $95.00\%$ | $95.00\%$ | $+0.00\%$ |
| **09** | `9_random_missing` | $72.67\%$ | $100.00\%$ | $72.67\%$ | $72.67\%$ | $+0.00\%$ |
| **10** | `10_systematic_missing` | $90.33\%$ | $100.00\%$ | $90.33\%$ | $90.33\%$ | $+0.00\%$ |
| **11** | `11_resistance_correlated_missing` | $85.67\%$ | $100.00\%$ | $85.67\%$ | $85.67\%$ | $+0.00\%$ |
| **12** | `12_heterogeneous_baselines` | $94.67\%$ | $100.00\%$ | $94.67\%$ | $94.67\%$ | $+0.00\%$ |
| **13** | `13_insufficient_history` | $0.00\%$ | *Undefined ($0/0$)* | $0.00\%$ | $0.00\%$ | $+0.00\%$ |
| **14** | `14_high_variability` | $90.33\%$ | $97.83\%$ | $88.33\%$ | $88.38\%$ | $-0.05\%$ |
| **15** | `15_shift_onset_early` | $92.00\%$ | $100.00\%$ | $92.00\%$ | $92.00\%$ | $+0.00\%$ |
| **Shift Scenarios Mean** | *(13 Scenarios)* | **$84.00\%$** | **$95.87\%$** | **$80.38\%$** | **$80.53\%$** | **$-0.15\%$** |
| **All Scenarios Mean** | *(15 Scenarios)* | **$79.20\%$** | — | — | — | — |

#### Key Insights from the Audit:
1. Within every individual scenario, the discrepancy between the micro-averaged overall sensitivity and the macro-product of scenario averages is **negligible ($\le 0.06$ percentage points)**, confirming that cross-seed covariance within scenarios is minimal.
2. Across the 13 shift scenarios pooled together, the mean coverage is **$84.00\%$**, the mean conditional sensitivity (over the 12 scenarios where monitoring occurred) is **$95.87\%$**, and the mean overall sensitivity is **$80.38\%$**.
   $$0.8400 \times 0.9587 = 0.8053 \implies 80.53\% \approx 80.38\%$$
   The small 0.15 pp gap is attributable to Scenario 13 having $C=0\%$ (conditional sensitivity undefined).
3. The figure **$79.20\%$** represents coverage averaged across **all 15 benchmark scenarios** (incorporating Scenario 1 with 96.0% and Scenario 6 with 0.0%):
   $$\bar{C}_{\text{all}} = \frac{13 \times 84.00\% + 96.00\% + 0.00\%}{15} = \frac{1188.00}{15} = 79.20\%$$
4. **Manuscript Directive:** The manuscript must explicitly report both $\bar{C}_{\text{shift}} = 84.00\%$ (for shift detection comparisons) and $\bar{C}_{\text{all}} = 79.20\%$ (for overall network quality gating).

---

## 3. Mathematical Validity of the Rule of Three Under Serial Correlation

### 3.1 The Classical Independent Rule of Three
In Scenario 1 (`1_stable`), evaluating Strategy C (Integrity-Gated CUSUM) across 30 seeds $\times$ 10 laboratories $\times$ 24 monitoring months yielded:
$$N_{\text{obs}} = 7{,}200 \text{ active laboratory-months}, \quad X_{\text{alerts}} = 0$$

Under the assumption of $N$ independent and identically distributed (i.i.d.) Bernoulli trials with constant false-alarm probability $p$:
$$P(X = 0) = (1 - p)^N \ge 0.05$$
$$\ln(1 - p) \approx -p \implies -N p \ge \ln(0.05) \approx -2.9957 \implies p \le \frac{2.9957}{N} \approx \frac{3}{N}$$
For $N = 7{,}200$:
$$p_{\text{upper, nominal}} \approx \frac{3}{7{,}200} \approx 0.0004167 \implies \mathbf{0.042\%}$$

### 3.2 Violation of Independence Assumptions
In prospective biosurveillance, the $N = 7{,}200$ observations violate the i.i.d. assumption through two distinct physical and statistical mechanisms:
1. **Markovian Serial Autocorrelation:** The CUSUM accumulator evolves as $S_t = \max(0, S_{t-1} + Z_t)$. If a stochastic perturbation causes $S_t > 0$, the probability of an alert at month $t+1$ is strictly conditioned on the elevated state $S_t$, violating temporal independence across consecutive months within the same facility.
2. **Intra-Laboratory Parameter Clustering:** All 24 prospective monitoring observations for facility $i$ share the exact same Phase I estimated baseline parameter $\hat{p}_{0, i}$. An underestimation error in $\hat{p}_{0, i}$ persists across the entire 24-month horizon, creating positive correlation across observations from that laboratory.

Because of this positive intra-cluster correlation, the *effective sample size* $N_{\text{eff}}$ is strictly smaller than the nominal count:
$$N_{\text{eff}} = \frac{N}{1 + (m - 1)\rho} \ll 7{,}200$$
where $m = 24$ months per lab and $\rho > 0$ is the intra-cluster correlation coefficient.

### 3.3 The Laboratory Stream as the Independent Experimental Unit
While individual laboratory-months within a facility are correlated, the **laboratory streams across independent simulation seeds are fully independent**:
$$N_{\text{streams}} = 30 \text{ seeds} \times 10 \text{ laboratories} = 300 \text{ independent longitudinal streams}$$

In Milestone 6, across all 300 independent streams in Scenario 1, the number of false-alarm episodes was **0** ($\text{FAE} = 0.00$ episodes per lab).

Applying the Rule of Three at the stream level:
$$P(\text{in-control stream experiences } \ge 1 \text{ false alarm over 24 months}) \le \frac{3}{300} = \mathbf{1.0\%}$$

### 3.4 Manuscript Rule:
> [!CAUTION]
> The manuscript must **NOT** cite an unqualified $0.042\%$ bound as an exact statistical theorem without declaring the i.i.d. assumption. The manuscript must state:
> *"Across 7,200 active laboratory-months in Scenario 1, CUSUM generated zero false alarms. Under a naive i.i.d. assumption, the nominal 95% upper confidence bound for observation-level false alert probability is $3/7{,}200 \approx 0.042\%$. When evaluated at the level of independent 24-month laboratory streams ($N=300$), accounting for intra-facility serial correlation, the 95% upper bound for a laboratory experiencing any false alarm episode over a 2-year horizon is $3/300 = 1.0\%$."*

---

## 4. In-Control Average Run Length ($\text{ARL}_0$) Audit

### 4.1 Provenance and Code Audit
A systematic search for $\text{ARL}_0$ across the repository confirms:
- The claim *"$\text{ARL}_0 > 500$ months"* appears **only once** in the entire codebase, in the prose narrative of `experiments/results/milestone_6/milestone_6_scientific_audit.md` (line 73):
  > *"The Average Run Length under $H_0$ ($ARL_0$) for $h=8.0$ is large (estimated $> 500$ months), well exceeding the 24-month monitoring horizon of this synthetic benchmark."*
- There is **no Python function, script, or test** in the repository that computes $\text{ARL}_0$ via Markov chain transition matrices (Brook & Evans, 1972) or Fredholm integral equations.
- The 24-month monitoring window of the synthetic benchmark ($T_{\text{mon}} = 24$) right-censors all in-control series, making it mathematically impossible to directly observe a mean run length of 500 months from empirical data alone.

### 4.2 Theoretical Basis of the Estimate
Under $H_0$, the true resistance probability is $p_0$. The sequential increment is:
$$Z_t = r_t \ln\left(\frac{p_1}{p_0}\right) + (n_t - r_t)\ln\left(\frac{1 - p_1}{1 - p_0}\right)$$
The expected increment per isolate under $H_0$ is negative:
$$\mathbb{E}_{H_0}\left[\frac{Z_t}{n_t}\right] = - D_{\text{KL}}(p_0 \parallel p_1) = - \left[ p_0 \ln\frac{p_0}{p_1} + (1 - p_0)\ln\frac{1 - p_0}{1 - p_1} \right] < 0$$
For $p_0 = 0.05$ and target $p_1 = 0.15$:
$$D_{\text{KL}}(0.05 \parallel 0.15) \approx 0.0538$$
For an average monthly volume of $n_t = 100$ isolates:
$$\mathbb{E}_{H_0}[Z_t] = -100 \times 0.0538 = -5.38 \text{ per month}$$
Because each month exerts a strong negative drift of $-5.38$, reaching a barrier of $h = 8.0$ requires an extreme succession of positive stochastic fluctuations. By Wald's identity and Siegmund's approximations for boundary crossing of random walks with negative drift:
$$\text{ARL}_0 \approx \frac{e^{|s| h}}{2 |s|^2 \sigma^2} \gg 100 \text{ months}$$

### 4.3 Manuscript Directive:
> [!IMPORTANT]
> The manuscript must **prohibit an unqualified claim that $\text{ARL}_0 > 500$ months has been formally derived or empirically measured**.  
> **Permitted Wording:**  
> *"The CUSUM decision threshold $h=8.0$ was tuned to enforce an empirical false-alert rate of 0.00% across 24-month in-control horizons, consistent with a theoretical in-control Average Run Length ($\text{ARL}_0$) that substantially exceeds routine multi-year operational surveillance periods."*

---

## 5. Missed-Shift Rate Mathematical Decomposition

### 5.1 Code-Level Implementation in `src/integrated_evaluator.py`
Examining lines 400–415 of `src/integrated_evaluator.py`:

```python
# window_end = change_point + self.detection_window_months (where window = 12 months)
for lab in labs:
    lab_post = all_scored[(all_scored["lab_id"] == lab) & (all_scored["month"] >= change_point)].sort_values("month")
    lab_alerts = lab_post[lab_post["alert"] == True]
    if not lab_alerts.empty:
        first_m = int(lab_alerts.iloc[0]["month"])
        labs_any_post += 1
        delays.append(float(first_m - change_point))
        if first_m < window_end:
            labs_in_window += 1

sens_window = labs_in_window / float(n_labs_total) if n_labs_total > 0 else 0.0
sens_any = labs_any_post / float(n_labs_total) if n_labs_total > 0 else 0.0
missed_rate = (n_labs_total - labs_any_post) / float(n_labs_total) if n_labs_total > 0 else 0.0
```

### 5.2 Mathematical Identity
From line 414:
$$\text{missed\_rate} = \frac{N_{\text{total}} - N_{\text{any\_post}}}{N_{\text{total}}} = 1.0 - \frac{N_{\text{any\_post}}}{N_{\text{total}}} = \mathbf{1.0 - S_{\text{overall, any}}}$$

Thus, **Missed-Shift Rate is identically the complement of Any-Post Overall Sensitivity**:
$$\text{Missed Shift Rate} \equiv 1 - S_{\text{overall, any}}$$

### 5.3 Why Missed-Shift Rate Differs from $1 - S_{\text{overall, window}}$
Because $N_{\text{any\_post}} \ge N_{\text{in\_window}}$:
$$S_{\text{overall, any}} \ge S_{\text{overall, window}}$$
$$\text{Missed Shift Rate} = 1 - S_{\text{overall, any}} \le 1 - S_{\text{overall, window}}$$

If a laboratory detects a shift at month $t = \text{change\_point} + 14$ (which is beyond the 12-month detection window):
- It is **not** counted in $S_{\text{overall, window}}$ (which strictly measures prompt detection).
- It **is** counted in $S_{\text{overall, any}}$ (because the shift was eventually detected).
- Consequently, it is **not** counted as a missed shift in `missed_rate`.

### 5.4 Empirical Verification from Benchmark Outputs
Auditing the summary metrics in `strategy_comparison_summary.csv` across 13 shift scenarios:

| Strategy | Overall Window Sens. ($S_{\text{overall, win}}$) | Overall Any Sens. ($S_{\text{overall, any}}$) | Missed-Shift Rate ($\text{MSR}$) | Verification Check ($S_{\text{overall, any}} + \text{MSR}$) |
| :--- | :---: | :---: | :---: | :---: |
| **Fixed Threshold (Strategy A)** | $79.18\%$ | $81.64\%$ | **$18.36\%$** | $81.64\% + 18.36\% = \mathbf{100.00\%}$ |
| **Unscreened CUSUM (Strategy B)** | $88.08\%$ | $89.51\%$ | **$10.49\%$** | $89.51\% + 10.49\% = \mathbf{100.00\%}$ |
| **Integrity-Gated CUSUM (Strategy C)** | $80.38\%$ | $81.74\%$ | **$18.26\%$** | $81.74\% + 18.26\% = \mathbf{100.00\%}$ |
| **Review-Override CUSUM (Strategy D)** | $85.15\%$ | $86.59\%$ | **$13.41\%$** | $86.59\% + 13.41\% = \mathbf{100.00\%}$ |

### 5.5 Resolution:
1. `missed_shift_rate` is **strictly the complement of overall sensitivity across the entire post-shift period**:
   $$\text{MSR} = 1 - S_{\text{overall, any}}$$
2. It differs from $1 - S_{\text{overall, window}}$ by exactly the fraction of laboratories that alarmed late (between month 12 and month 24 post-shift):
   $$(1 - S_{\text{overall, window}}) - \text{MSR} = S_{\text{overall, any}} - S_{\text{overall, window}} = 81.74\% - 80.38\% = 1.36\%$$
3. It differs from $1 - S_{\text{cond}}$ because $S_{\text{cond}}$ excludes unmonitored laboratories from its denominator. For Gated CUSUM:
   $$1 - S_{\text{cond}} = 1 - 0.9587 = 4.13\% \neq 18.26\%$$
   The difference ($18.26\% - 4.13\% = 14.13\%$) represents shifts occurring in facilities that were excluded from monitoring by the baseline integrity gate ($1 - C \approx 16.00\%$).

---

## 6. Summary of Authoritative Metric Formulas for Manuscript

| Manuscript Term | Exact Formula | Evaluator Variable | Denominator |
| :--- | :--- | :--- | :--- |
| **Monitoring Coverage Fraction ($C$)** | $\frac{N_{\text{monitored}}}{N_{\text{total}}}$ | `pct_labs_monitored` | All candidate laboratories ($N=10$) |
| **Conditional Window Sensitivity ($S_{\text{cond}}$)** | $\frac{N_{\text{detected\_in\_window}}}{N_{\text{monitored}}}$ | *(derived)* | Monitored laboratories ($N_{\text{monitored}}$) |
| **Overall Network Window Sensitivity ($S_{\text{overall}}$)** | $\frac{N_{\text{detected\_in\_window}}}{N_{\text{total}}}$ | `detection_sensitivity_in_window` | All network laboratories ($N_{\text{total}}$) |
| **Overall Any-Post Sensitivity ($S_{\text{overall, any}}$)** | $\frac{N_{\text{detected\_any\_post}}}{N_{\text{total}}}$ | `detection_sensitivity_any_post` | All network laboratories ($N_{\text{total}}$) |
| **Missed-Shift Rate ($\text{MSR}$)** | $1 - S_{\text{overall, any}}$ | `missed_shift_rate` | All network laboratories ($N_{\text{total}}$) |
| **Observation False-Alert Rate ($\text{FAR}_{\text{obs}}$)** | $\frac{\text{Alerts in in-control periods}}{\text{Scored in-control lab-months}}$ | `stable_false_alert_rate_obs` | Scored in-control observations |
| **False-Alarm Episodes per Lab ($\text{FAE}$)** | $\frac{\text{Alert transitions in in-control periods}}{N_{\text{total}}}$ | `false_alarm_episodes_per_lab` | All network laboratories ($N=10$) |
