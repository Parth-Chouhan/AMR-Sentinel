# AMR Sentinel — Milestone 8.6
## Figure and Table Plan for Academic Manuscript

**Document:** `experiments/results/milestone_8_6/figure_and_table_plan.md`  
**Milestone:** 8.6 — Research Synthesis & Manuscript Preparation  
**Date:** November 2026  
**Status:** Completed  

---

## 1. Overview of Display Items

The manuscript incorporates **6 Figures** and **5 Tables** designed to provide complete quantitative transparency, bridging theoretical problem formulation, synthetic benchmark evaluations, and external AST feasibility findings.

---

## 2. Table Specifications

### Table 1: Comparative Landscape of Antimicrobial Resistance Surveillance Systems
- **Caption:** *Comparison of established global, regional, facility-level, and SPC-based antimicrobial resistance surveillance frameworks with the AMR Sentinel evaluation architecture.*
- **Columns:** System / Reference, Surveillance Level, Analytical Model, Phase I Baseline Handling, Sample Volume & Quality Gating, Operational Latency, Primary Limitations, Relationship to This Work.
- **Data Source:** [`experiments/results/milestone_8/literature_comparison_matrix.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/literature_comparison_matrix.csv).
- **Placement:** Section 4 (Background and Related Work).

### Table 2: The 15 Benchmark Stress Scenarios
- **Caption:** *Structural parameterizations and stress mechanisms across the 15-scenario synthetic evaluation benchmark.*
- **Columns:** Scenario ID, Scenario Name, In-Control Baseline ($p_0$), Shift Magnitude ($\Delta$), True Shift Month ($t^*$), Volume Distribution ($N \sim \text{NegBinom}$), Primary Stress Mechanism, Evaluation Objective.
- **Data Source:** [`experiments/results/milestone_6/integrated_run_metadata.json`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_6/integrated_run_metadata.json), [`experiments/results/milestone_8/scenario_performance_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/scenario_performance_summary.csv).
- **Placement:** Section 7 (Synthetic Experimental Design).

### Table 3: Overall Performance Comparison Across Four Surveillance Strategies
- **Caption:** *Aggregate performance metrics across 450 paired simulation runs (30 independent seeds, 15 scenarios) comparing Fixed Thresholding, Unscreened CUSUM, Integrity-Gated CUSUM, and Review-Override CUSUM.*
- **Columns:** Strategy ID, Strategy Description, Network Monitoring Coverage Fraction ($C$), Observation-Level False Alert Rate ($\text{FAR}_{\text{obs}}$), False Alarm Episodes per Lab ($\text{FAE}$), Conditional Detection Sensitivity ($S_{\text{cond}}$), Overall Network Sensitivity ($S_{\text{overall}}$), Missed-Shift Rate ($\text{MSR}$), Median Delay (months), Mean Delay (months), Scored Alert Burden (%).
- **Data Source:** [`experiments/results/milestone_8/strategy_comparison_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/strategy_comparison_summary.csv).
- **Placement:** Section 11 (Experimental Results).

### Table 4: Scenario-by-Scenario Performance Breakdown for Integrity-Gated CUSUM
- **Caption:** *Detailed performance of Strategy C (Integrity-Gated CUSUM: $\delta=0.10, h=8.0$) across all 15 individual benchmark stress scenarios.*
- **Columns:** Scenario ID, Scenario Name, Monitoring Coverage ($C$), Conditional Sensitivity ($S_{\text{cond}}$), Overall Sensitivity ($S_{\text{overall}}$), Missed-Shift Rate ($\text{MSR}$), Median Delay (months), Observation FAR (%), False Alarm Episodes per Lab.
- **Data Source:** [`experiments/results/milestone_8/scenario_performance_summary.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/scenario_performance_summary.csv).
- **Placement:** Section 11 (Experimental Results).

### Table 5: External NCBI AST Dataset Profile & Metadata Feasibility Summary
- **Caption:** *Summary of 7,219 external NCBI meropenem AST records for Escherichia coli and Shigella, detailing phenotype distributions, testing standards, quantitative MIC distributions, date precisions, and provenance classifications.*
- **Columns:** Metadata Category, Metric / Variable, Total Count / Value, Percentage / 95% Confidence Interval, Feasibility Decision for Facility CUSUM, Primary Limitation.
- **Data Source:** [`experiments/results/milestone_7/milestone_7_3/milestone_7_3_analysis_summary.json`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_7/milestone_7_3/milestone_7_3_analysis_summary.json), [`experiments/results/milestone_8/external_data_limitations_matrix.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/external_data_limitations_matrix.csv).
- **Placement:** Section 12 (External AST Descriptive Analysis and Feasibility Limitations).

---

## 3. Figure Specifications

### Figure 1: Architectural Workflow of the AMR Sentinel Surveillance Pipeline
- **Type:** Multi-panel conceptual and flow diagram.
- **Panels:**
  - Panel A: Phase I Baseline Integrity Screening (raw monthly counts $\to$ volume sufficiency $\to$ Davies GLR changepoint test $\to$ logistic trend test $\to$ 3-state gate).
  - Panel B: Phase II Sequential Binomial CUSUM Monitoring (LLR increment accumulation with discrete sample-size conditioning and $Z=0$ missingness handling $\to$ threshold $h=8.0$ alerting).
  - Panel C: Decoupled Reporting Metrics ($C$, $S_{\text{cond}}$, $S_{\text{overall}}$, $\text{FAR}_{\text{obs}}$, $\text{FAE}$, detection delay).
- **Placement:** Section 5 (Methodology Overview).

### Figure 2: The Phase I Baseline Integrity Gate Decision Tree
- **Type:** Algorithmic flowchart.
- **Content:** Explicit threshold logic for `ACCEPTED`, `REVIEW`, and `REJECTED` dispositions based on $N_{\text{cal}} \ge 100$, $T_{\text{valid}} \ge 6$, Davies GLR supremum statistic $p$-value, and logistic trend Wald test $p$-value.
- **Placement:** Section 7 (Baseline Integrity Assessment).

### Figure 3: Core Surveillance Performance Trade-Offs Across Four Strategies
- **Type:** Multi-panel grouped bar and box-plot visualization.
- **Panels:**
  - Panel A: Observation False Alert Rate ($\text{FAR}_{\text{obs}}$) and False Alarm Episodes per Lab ($\text{FAE}$) during in-control stable periods (comparing Fixed Threshold vs CUSUM variants).
  - Panel B: Conditional Detection Sensitivity ($S_{\text{cond}}$) vs Overall Network Sensitivity ($S_{\text{overall}}$) across 13 shift scenarios.
  - Panel C: Network Monitoring Coverage Fraction ($C$) across all 15 scenarios.
- **Existing Asset Reference:** Milestone 6 plots `fig02_strategy_comparison.png` and `fig03_coverage_sensitivity_tradeoff.png`.
- **Placement:** Section 11 (Experimental Results).

### Figure 4: Detection Delay as a Function of Resistance Shift Dynamics
- **Type:** Interval and distribution plot.
- **Panels:**
  - Panel A: Detection delay distribution (median and IQR) across shift magnitudes: Subtle ($\Delta=+0.05$), Nominal ($\Delta=+0.15$), and Large ($\Delta=+0.25$).
  - Panel B: Detection delay under abrupt step shift versus 6-month gradual linear ramp.
  - Panel C: Detection delay under varying testing volumes ($\mu=30$ vs $\mu=100$ vs $\mu=600$ isolates/month).
- **Existing Asset Reference:** Milestone 6 plot `fig05_detection_delay_distributions.png`.
- **Placement:** Section 11 (Experimental Results).

### Figure 5: The Coverage–Sensitivity Duality Across 15 Benchmark Scenarios
- **Type:** Paired scatter and scenario trajectory plot.
- **Content:** Compares conditional sensitivity ($S_{\text{cond}}$) and overall network sensitivity ($S_{\text{overall}}$) as a function of monitoring coverage ($C$) across all 15 benchmark scenarios, visually demonstrating how baseline gating protects against contamination (Scenario 6) while exposing the coverage penalty of insufficient data (Scenario 13).
- **Existing Asset Reference:** Milestone 6 plot `fig04_scenario_performance_heatmap.png`.
- **Placement:** Section 11 (Experimental Results).

### Figure 6: External Observational Reality: NCBI Meropenem AST Dataset
- **Type:** Multi-panel epidemiological distribution plot.
- **Panels:**
  - Panel A: Quantitative MIC distribution across 7,205 broth microdilution records (log2 scale, highlighting CLSI and EUCAST susceptible breakpoints).
  - Panel B: CLSI (0.64%) versus EUCAST (5.44%) phenotypic resistance rates with Wilson score 95% confidence intervals, highlighting the 50.47% uninterpreted EUCAST records.
  - Panel C: Geographic distribution of submitted records across top countries (78.17% USA concentration).
  - Panel D: Collection date precision distribution (53.79% year-only vs 42.27% day-level vs 3.95% year-month).
- **Existing Asset Reference:** Milestone 7.3 plots `fig1_phenotype_and_organism_distribution.png`, `fig2_quantitative_mic_and_disk_distributions.png`, `fig3_geographic_resistance_distribution.png`, and `fig4_temporal_annual_and_monthly_trends.png`.
- **Placement:** Section 12 (External AST Descriptive Analysis and Feasibility Limitations).
