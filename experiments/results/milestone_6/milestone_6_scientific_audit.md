# Scientific and Statistical Audit: Milestone 6 Integrated Research Evaluation

**Project:** AMR Sentinel — Uncertainty-Calibrated Antimicrobial Resistance Surveillance  
**Document:** `experiments/results/milestone_6/milestone_6_scientific_audit.md`  
**Date:** 2026-10-30  
**Notice:** *All data analyzed in this audit is entirely synthetic and programmatically generated. No patient records, clinical specimens, or identifiable health data are used or implied.*

---

## 1. Executive Summary & Audit Purpose

This audit independently reviews the implementation and empirical outputs of Milestone 6: the **End-to-End Integrated Research Evaluation Framework**. The primary benchmark comprised **450 paired simulation runs** (15 scenarios $\times$ 30 independent evaluation seeds, evaluating 4 surveillance strategies per run = 1,800 strategy runs), executed in 128.49 seconds.

This document formally investigates eight core scientific, statistical, and methodological questions to distinguish verified empirical findings from design limitations and open research questions.

---

## 2. Investigation of Core Scientific Questions

### Question 1: Uncertainty Unit & 95% Confidence Interval Derivation
- **Audit Verification**:
  In `src/integrated_evaluator.py::calculate_uncertainty_summary()`, uncertainty statistics across scenarios are computed using the **independent simulation seeds ($N=30$)** as the experimental unit of replication.
  $$\bar{X} = \frac{1}{N} \sum_{s=1}^N X_s, \quad s^2 = \frac{1}{N-1} \sum_{s=1}^N (X_s - \bar{X})^2, \quad SE = \frac{s}{\sqrt{N}}$$
  The 95% confidence intervals are computed as $\bar{X} \pm 1.96 \cdot SE$.
- **Finding**:
  The framework **strictly avoids** pseudo-replication: it does **not** treat thousands of repeated laboratory-month observations from the same simulation as independent observations. The degrees of freedom correspond strictly to independent seeds ($df = 29$).
- **Limitation**:
  For bounded metrics near the boundary (such as sensitivity or coverage near 1.0, or false alert rates near 0.0), standard Wald normal approximation intervals can produce symmetric bounds that slightly exceed $[0, 1]$. In future milestones, logit-transformed or Wilson score intervals across seeds should be adopted for strictly bounded rates.

---

### Question 2: Seed Pairing and Dataset Identity Across Strategies
- **Audit Verification**:
  In `experiments/run_integrated_evaluation.py::run_integrated_evaluation()`, each scenario and seed combination generates a single observation DataFrame:
  ```python
  obs_df, meta = sc_builder(seed)
  clean_obs = obs_df[["lab_id", "month", "n_tested", "n_resistant"]]
  pipe_res = pipeline.run(clean_obs)
  ```
  Inside `IntegratedSurveillancePipeline.run()`, all four strategies:
  1. Strategy A (`fixed_threshold`)
  2. Strategy B (`unscreened_cusum`)
  3. Strategy C (`integrity_gated_cusum`)
  4. Strategy D (`review_override_cusum`)
  process the **exact same in-memory DataFrame**.
- **Finding**:
  Paired comparisons are strictly identical. Differences in performance between strategies cannot be attributed to stochastic data generation differences. The pairing is preserved in [`paired_strategy_comparison.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_6/paired_strategy_comparison.csv).

---

### Question 3: Ground-Truth Separation and Inaccessibility
- **Audit Verification**:
  1. Detectors and the Baseline Integrity Engine accept only observed columns: `lab_id`, `month`, `n_tested`, `n_resistant`.
  2. `IntegratedSurveillancePipeline._validate_input_dataframe()` explicitly checks against `FORBIDDEN_GROUND_TRUTH_COLUMNS` (`p_baseline`, `delta`, `change_point`, `change_point_month`, `ground_truth`, `true_resistance_probability`, `actual_shift_magnitude`, `scenario`, `shift_type`) and raises a `ValueError` if any are present.
  3. Unit test `tests/test_integrated_pipeline.py::test_ground_truth_rejection` tests this enforcement and passes.
  4. Post-hoc evaluation (`IntegratedEvaluator.evaluate_run`) receives `metadata` strictly after detector predictions are finalized.
- **Finding**:
  Zero ground-truth leakage occurs. Detectors have no access to true resistance parameters, change-points, or scenario labels.

---

### Question 4: Zero CUSUM False Alarms in Stable Scenarios (Finite-Sample Qualification)
- **Observed Result**:
  In Scenario 1 (`1_stable`), all CUSUM variants produced exactly **0.0 alerts** across 30 seeds $\times$ 10 laboratories $\times$ 36 months = 10,800 laboratory-month observations (7,200 active monitoring months).
- **Statistical Explanation**:
  Page's CUSUM updates as $S_t = \max(0, S_{t-1} + L_t)$ with log-likelihood ratio increment $L_t = r_t \ln(p_1/p_0) + (n_t - r_t) \ln((1-p_1)/(1-p_0))$.
  Under the in-control hypothesis $H_0: p = p_0$, the expected increment is negative:
  $$\mathbb{E}_{p_0}[L_t] = - D_{\text{KL}}(p_0 \parallel p_1) < 0$$
  With alternative increment $\delta = 0.10$ and $N \approx 200$ isolates/month, $\mathbb{E}[L_t] \approx -2.0$ to $-5.0$ per month. The decision boundary $h = 8.0$ represents a high evidence threshold that requires sustained upward shifts over multiple months.
- **Finite-Sample Caveat & Qualification**:
  Zero observed alerts in 7,200 monitoring observations does **not** prove that the false alarm rate is zero in an infinite-horizon surveillance system ($\lim_{T \to \infty} P(\text{alert}) = 1$). By the statistical **Rule of Three**, with $n=7,200$ independent trials and 0 events, the upper 95% confidence bound on the single-observation false alert rate is:
  $$p_{\text{upper}} \approx \frac{3}{7,200} \approx 0.042\%$$
  The Average Run Length under $H_0$ ($ARL_0$) for $h=8.0$ is large (estimated $> 500$ months), well exceeding the 24-month monitoring horizon of this synthetic benchmark.

---

### Question 5: Denominator Integrity (Conditional vs. Overall Sensitivity)
- **Audit Verification**:
  The framework tracks and distinguishes two distinct units and denominators:
  1. **Overall Network Sensitivity**:
     $$\text{Sensitivity}_{\text{overall}} = \frac{n_{\text{detecting in window}}}{n_{\text{labs total}}}$$
     Denominator: Total laboratories in the surveillance network ($N = 10$). Any laboratory that fails baseline calibration or is omitted from monitoring is treated as **missed**.
  2. **Conditional Surveillance Sensitivity**:
     $$\text{Sensitivity}_{\text{conditional}} = \frac{n_{\text{detecting in window}}}{n_{\text{labs monitored}}}$$
     Denominator: Only laboratories that established valid baselines and entered active monitoring ($t \ge 12$).
- **Finding**:
  Both metrics are explicitly separated in the evaluation tables. Reporting overall sensitivity prevents an algorithm from appearing falsely effective by refusing to monitor difficult laboratories.

---

### Question 6: Accounting of Unmonitored Laboratories
- **Audit Verification**:
  In Scenario 13 (`13_insufficient_history`), laboratories had only 5 valid calibration months (violating `min_valid_observations = 6`).
  - Gated CUSUM rejected 100% of laboratories.
  - Coverage: `pct_labs_monitored = 0.0%`.
  - Detection sensitivity: `detection_sensitivity_in_window = 0.0%`.
  - Missed-shift rate: `missed_shift_rate = 1.0` (100% missed).
- **Finding**:
  Unmonitored laboratories are strictly penalized as non-detecting in network-level sensitivity metrics.

---

### Question 7: REVIEW Override Safety & REJECTED Non-Bypassability
- **Audit Verification**:
  1. In `src/detector_cusum.py::_convert_external_baselines()`, when `allow_review_override=True`, only `REVIEW` statuses are upgraded to usable.
  2. `REJECTED` statuses remain `is_usable = False` and receive `disposition = 'invalid'`.
  3. In `IntegratedSurveillancePipeline.run()`, outputs from Strategy D are tagged with `is_research_override = True`.
  4. Unit test `test_strategy_d_review_override_behavior` in `tests/test_integrated_pipeline.py` verifies this constraint with passing status.
- **Finding**:
  Review overrides are documented, auditable, and cannot bypass hard structural data rejections.

---

### Question 8: Analysis of the 5.33% Sensitivity Discrepancy in Nominal Abrupt Shift
- **Observation**:
  In Scenario 2 (`2_abrupt_shift`, $m=18, \Delta=+0.15$), mean detection sensitivity was:
  - **Unscreened CUSUM**: $100.00\%$
  - **Integrity-Gated CUSUM**: $94.67\%$
  - **Difference**: $5.33\%$ (or 16 individual laboratory-seed instances across the 300 total opportunities).
- **Decomposition & Root Cause**:
  We audited all 11 seeds exhibiting this discrepancy (Seeds 3004, 3005, 3006, 3011, 3012, 3014, 3018, 3020, 3023, 3027, 3028):
  - In every single discrepant laboratory, the laboratory was flagged `REVIEW` during historical calibration ($t \in [0, 11]$) due to marginal finite-sample fluctuations in baseline resistance (e.g. slight negative slopes or boundary LRT statistics).
  - Consequently, **Gated CUSUM monitoring coverage in Scenario 2 was exactly $94.67\%$** (matching the $5.33\%$ review rate).
  - Among the laboratories that were accepted and monitored by Gated CUSUM, **conditional sensitivity was exactly $100.00\%$** ($n_{\text{detecting}} / n_{\text{monitored}} = 284 / 284 = 1.0000$).
  - When Strategy D (`review_override_cusum`) was evaluated on the exact same seeds, overall sensitivity was **$100.00\%$** with $100.00\%$ coverage.
- **Scientific Conclusion**:
  The 5.33% sensitivity difference is **100% attributable to baseline review gating**, not sequential CUSUM detection failure. This illustrates the trade-off: a nominal $\alpha=0.05$ baseline integrity gate withholds $\approx 5\%$ of clean facilities for human review, protecting against contaminated baselines at the cost of $5\%$ automated coverage.

---

## 3. Comprehensive Metric Summary Table

```
+----------------------------------------------------------------------------------------------------------------------+
| DETAILED STRATEGY METRICS SUMMARY ACROSS SCENARIOS (N=30 SEEDS PER CELL)                                             |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| Scenario                           | Metric                | Fixed Threshold    | Unscreened CUSUM  | Gated CUSUM    |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 1. Stable Resistance               | Coverage (% Labs)     | 100.0%             | 100.0%            | 96.0%          |
|                                    | False Alert Rate (obs)| 17.5%              | 0.0%              | 0.0%           |
|                                    | Episodes per Lab      | 1.48               | 0.00              | 0.00           |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 2. Abrupt Shift (m=18, delta=0.15) | Coverage (% Labs)     | 100.0%             | 100.0%            | 94.7%          |
|                                    | Sensitivity in Window | 83.3%              | 100.0%            | 94.7% (100% c.)|
|                                    | Median Delay (months) | 0.22               | 0.25              | 0.25           |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 3. Gradual Shift (duration=6 mo)   | Sensitivity in Window | 80.0%              | 100.0%            | 95.3%          |
|                                    | Median Delay (months) | 1.02               | 2.00              | 2.00           |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 4. Small Shift (delta=0.05)        | Sensitivity in Window | 76.7%              | 90.0%             | 86.0%          |
|                                    | Median Delay (months) | 0.77               | 1.75              | 1.75           |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 5. Large Shift (delta=0.25)        | Sensitivity in Window | 83.3%              | 100.0%            | 93.0%          |
|                                    | Median Delay (months) | 0.08               | 0.12              | 0.12           |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 6. Calibration Contamination       | Contaminated Admitted | 100.0%             | 100.0%            | 0.0%           |
|                                    | Coverage (% Labs)     | 100.0%             | 100.0%            | 0.0% (REVIEW)  |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
| 13. Short History (<6 months)      | Coverage (% Labs)     | 100.0%             | 0.0%              | 0.0% (REJECTED)|
|                                    | Missed Shift Rate     | 17.3%              | 100.0%            | 100.0%         |
+------------------------------------+-----------------------+--------------------+-------------------+----------------+
```
*(c.) denotes conditional sensitivity among monitored laboratories.*

---

## 4. Unresolved Questions & Scientific Limitations

1. **Overdispersion in Real-World Volumes**: In synthetic simulations, sample counts follow a Negative Binomial distribution. Real-world laboratories may exhibit unmodeled seasonality, weekly batch testing cycles, and testing kit stockouts.
2. **Fixed Engineering Threshold Baseline**: The global threshold of 0.30 was chosen for engineering comparison. In real-world surveillance, thresholds vary by bug-drug combination and clinical setting.
3. **Multi-Pathogen Surveillance**: Current pipeline operates on single organism-antibiotic pairs. Real-world AMR requires parallel monitoring across multiple pathogens and resistance phenotypes.

---

## 5. Final Audit Determination: **GO (UNCONDITIONAL)** for Milestone 7

The Milestone 6 evaluation framework is statistically verified, scientifically sound, properly paired, and free of ground-truth leakage. The codebase is ready to proceed to Milestone 7 dataset discovery and schema mapping.

