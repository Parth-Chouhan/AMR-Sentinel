# AMR Sentinel — Milestone 8.2: Comprehensive Scientific Literature Review
## Statistical Process Control, Antimicrobial Resistance Surveillance, and Baseline Integrity

**Document Version:** 1.0  
**Date:** November 2026  
**Status:** Completed  
**Milestone:** 8.2 — Literature Review & Problem Formulation  
**Workspace:** `AMR Sentinel`  
**Referenced BibTeX:** [`experiments/results/milestone_8/references.bib`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/references.bib)  
**Comparison Matrix:** [`experiments/results/milestone_8/literature_comparison_matrix.csv`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/literature_comparison_matrix.csv)

---

## 1. Executive Summary

Antimicrobial resistance (AMR) is among the most urgent global public health threats of the twenty-first century. While major international and national surveillance initiatives—including the World Health Organization Global Antimicrobial Resistance Surveillance System (WHO GLASS), the European Antimicrobial Resistance Surveillance Network (ECDC EARS-Net), and the Indian Council of Medical Research AMR Surveillance Network (ICMR AMRSN)—provide crucial epidemiological intelligence, they operate primarily as retrospective, aggregated reporting systems. These systems publish annual or biennial reports with typical reporting latencies of 12 to 24 months. Consequently, they are structurally incapable of functioning as acute, facility-level early-warning detectors for emerging resistance clusters, plasmid-mediated outbreak disseminations, or laboratory testing anomalies.

To bridge this operational latency gap, researchers have historically adapted Statistical Process Control (SPC) methods, originally developed for industrial quality assurance, to clinical and nosocomial biosurveillance. In particular, the Cumulative Sum (CUSUM) control chart (Page, 1954) and the Sequential Probability Ratio Test (SPRT; Wald, 1947) have demonstrated clear theoretical superiority over classic Shewhart memoryless charts for the detection of small-to-moderate, persistent shifts in resistance proportions.

However, an exhaustive review of published literature reveals three fundamental, unaddressed vulnerabilities in existing prospective AMR surveillance methodologies:
1. **The Unexamined Baseline Assumption:** Almost all published applications of CUSUM in healthcare surveillance assume that historical calibration data ("Phase I" in SPC taxonomy; Woodall, 2006) represent an in-control, uncontaminated, and stationary baseline process. In reality, historical laboratory data frequently contain pre-existing outbreaks, unrecognized shifts, and longitudinal trends. Calibrating CUSUM parameters on contaminated baselines inflates the target in-control proportion ($p_0$), leading to signal masking, delayed detection, or complete blindness to acute shifts.
2. **The Neglect of Variable Sample Volumes and Observation Sparsity:** Clinical microbiology laboratories experience substantial monthly volume fluctuations, seasonal surges, and periodic sparse sample counts ($n_t < 10$). Standard normal-approximation control charts and uncalibrated sequential tests suffer extreme false-alarm rates or computational breakdowns under low counts.
3. **The Conflation of Sensitivity with Monitoring Coverage:** Existing studies routinely evaluate detection algorithms only on pre-selected, perfectly stationary datasets. When applied across heterogeneous multi-facility networks, laboratories with insufficient volume or contaminated histories cannot be safely monitored. Current literature lacks a standardized framework that formally decouples *baseline eligibility gating* from *sequential change detection* and reports *monitoring coverage fraction* alongside detection performance.

This literature review systematically surveys the epidemiological surveillance landscape, traces the mathematical foundations of SPC in healthcare, analyzes previous hospital CUSUM implementations, identifies critical methodological gaps, and situates the AMR Sentinel framework within the established scientific record.

---

## 2. Review Methodology

### 2.1 Scope and Information Sources
The literature review surveyed peer-reviewed journals, institutional technical reports, international surveillance guidelines, and foundational textbooks across three interdisciplinary domains:
1. **Public Health and Epidemiology:** WHO GLASS, ECDC EARS-Net, ICMR AMRSN, US CDC, NCDC India, CDDEP/ResistanceMap.
2. **Applied Statistics and Quality Engineering:** *Journal of Quality Technology*, *Technometrics*, *Biometrika*, *Journal of the Royal Statistical Society*, *Journal of the American Statistical Association*.
3. **Clinical Microbiology and Nosocomial Infection Control:** *European Journal of Clinical Microbiology & Infectious Diseases*, *Infection Control & Hospital Epidemiology*, *The Lancet Infectious Diseases*, *Clinical Infectious Diseases*, *Bulletin of the WHO*.

### 2.2 Search Strategy and Query Formulations
Literature was identified through structured database searches using combinations of Boolean operators and controlled vocabulary terms:
- `("antimicrobial resistance" OR "antibiotic resistance" OR "AMR") AND ("surveillance" OR "early warning" OR "outbreak detection")`
- `("statistical process control" OR "CUSUM" OR "cumulative sum" OR "Shewhart" OR "EWMA") AND ("hospital acquired" OR "nosocomial" OR "bacteremia" OR "laboratory")`
- `("Phase I" OR "baseline calibration" OR "historical baseline") AND ("contamination" OR "control chart" OR "changepoint" OR "step shift")`
- `("WHONET" OR "SaTScan" OR "GLASS" OR "EARS-Net" OR "ICMR") AND ("sensitivity" OR "specificity" OR "latency")`

### 2.3 Inclusion and Exclusion Criteria
- **Inclusion Criteria:**
  - Methodological papers establishing foundational properties of sequential change detection (CUSUM, EWMA, SPRT, scan statistics).
  - Empirical studies implementing control charts or automated alert algorithms for multi-drug resistant organisms (MDROs) or healthcare-associated infections (HAIs).
  - Official reports and documentation from recognized national or global AMR surveillance networks.
  - Statistical literature addressing Phase I estimation error, baseline contamination, and nuisance parameters.
- **Exclusion Criteria:**
  - Purely in vitro pharmacological or molecular typing studies lacking longitudinal or temporal surveillance data.
  - Static machine-learning models predicting individual-patient resistance phenotypes without a sequential or prospective time-series component.
  - Informal commentaries, non-peer-reviewed blog posts, or unverified preprints lacking complete mathematical specifications.

---

## 3. The Landscape of Antimicrobial Resistance Surveillance

AMR surveillance operates across three distinct organizational tiers: global networks, national reference systems, and local hospital/laboratory software platforms. Understanding their operational scope and architectural constraints is necessary to define where prospective sequential surveillance is required.

### 3.1 Global and Continental Surveillance Networks

#### World Health Organization: GLASS
Launched in 2015 following the World Health Assembly Global Action Plan on Antimicrobial Resistance, the Global Antimicrobial Resistance and Use Surveillance System (GLASS; WHO, 2015; WHO, 2020) harmonizes AMR data collection across member states. GLASS prioritizes eight key human bacterial pathogens: *Escherichia coli*, *Klebsiella pneumoniae*, *Acinetobacter baumannii*, *Staphylococcus aureus*, *Streptococcus pneumoniae*, *Salmonella* spp., *Shigella* spp., and *Neisseria gonorrhoeae*, isolated from blood, urine, stool, and genital specimens.
- **Operational Cadence:** Annual aggregated data calls.
- **Statistical Output:** Descriptive resistance proportions with 95% Wilson score confidence intervals (Wilson, 1927), stratified by pathogen-antimicrobial pair and specimen type.
- **Limitations:** GLASS relies on self-reported national aggregation. Data submissions reflect substantial diagnostic and referral biases, particularly in low- and middle-income countries (LMICs) where blood cultures are disproportionately performed on patients failing first-line therapy (Limmathurotsakul et al., 2019). Most critically, annual reporting creates a 12-to-24-month latency, preventing GLASS from detecting local emergence events.

#### European Centre for Disease Prevention and Control: EARS-Net
EARS-Net (formerly EARSS) collects susceptibility data from invasive isolates (*Streptococcus pneumoniae*, *Staphylococcus aureus*, *Enterococcus faecalis*, *Enterococcus faecium*, *Escherichia coli*, *Klebsiella pneumoniae*, *Pseudomonas aeruginosa*, and *Acinetobacter* species) across 29 EU/EEA member states (ECDC, 2022).
- **Statistical Methods:** Annual descriptive statistics, population-weighted resistance estimates, and multi-year linear/logistic regression trend analyses using Generalized Estimating Equations (GEE) to account for repeated institutional sampling.
- **Limitations:** While EARS-Net enforces strict laboratory standards (EUCAST compliance, routine internal quality assurance), its aggregate national focus deliberately smooths out intra-hospital variance, precluding acute local outbreak intervention.

### 3.2 National Surveillance Networks

#### ICMR Antimicrobial Resistance Surveillance Network (AMRSN) — India
Established by the Indian Council of Medical Research, AMRSN tracks AMR across 30+ tertiary-care teaching medical centers in India (ICMR, 2023).
- **Epidemiological Context:** AMRSN documents very high baseline resistance rates among Gram-negative pathogens, with Carbapenem resistance reaching 35–45% in *E. coli*, 55–65% in *K. pneumoniae*, and over 75–80% in *Acinetobacter baumannii* isolated from intensive care units.
- **Analytical Scope:** Publishes annual reports aggregating cumulative susceptibilities by specimen, organism, and ward type (ICU vs non-ICU).
- **Relevance to AMR Sentinel:** The extreme baseline resistance observed in ICMR centers (often $\ge 50\%$) provides direct real-world evidence for why static fixed thresholds (e.g., universal 10% or 20% resistance cut-offs) are mathematically unviable. A static 20% threshold applied to an Indian tertiary ICU would remain permanently alarmed ($100\%$ alarm rate), completely destroying alert utility.

#### NCDC National Action Plan on AMR (NAP-AMR) & NARS-Net
India's National Centre for Disease Control (NCDC, 2017) coordinates the National Antimicrobial Resistance Surveillance Network (NARS-Net), aiming to expand surveillance beyond premier research centers to state medical colleges and district hospitals. A primary implementation challenge remains the high heterogeneity in laboratory infrastructure, information management systems, and testing volume.

#### ResistanceMap (Center for Disease Dynamics, Economics & Policy / Klein et al.)
ResistanceMap (Klein et al., 2018) collated global resistance and antibiotic consumption data, visualizing macro-epidemiological trends across countries.
- **Methodology:** Aggregated national estimates smoothed via loess and linear regressions.
- **Limitations:** It is an observational visualization tool without sequential monitoring capabilities; it does not process individual laboratory time-series.

### 3.3 Facility-Level Software and Outbreak Detection Systems

#### WHONET and SaTScan
WHONET (Stelling & O'Brien, 1997; O'Brien & Stelling, 2011) is a free desktop software system developed by the WHO Collaborating Centre for Surveillance of Antimicrobial Resistance. Utilized in over 2,000 laboratories worldwide, WHONET standardizes AST data entry, conversion, and local reporting.
- **Statistical Analytics:** Integrates SaTScan (Kulldorff, 1997; Kulldorff et al., 2005) to execute space-time permutation scan statistics and cluster detection algorithms.
- **Operational Differences from CUSUM:** SaTScan searches for space-time clusters by scanning cylindrical windows across coordinate space and calendar time. It is highly effective for identifying localized geospatial clusters (e.g., three patients with identical antibiograms on a single surgical ward within 5 days). However, it requires detailed spatial coordinates or granular ward identifiers, is computationally demanding, and is not designed for continuous, parameter-gated sequential longitudinal tracking of a single laboratory's background rate.

---

## 4. Statistical Process Control (SPC) in Healthcare

### 4.1 Foundations of Statistical Process Control
Statistical Process Control was formalized by Walter A. Shewhart (1931) to differentiate between "common cause" (inherent, random background noise) and "assignable cause" (systematic, non-random perturbations) variation in industrial manufacturing. Shewhart charts (such as the $p$-chart for proportions and $c$-chart for counts) evaluate each sequential observation $X_t$ against upper and lower control limits (typically set at $\mu_0 \pm 3\sigma$).

Because Shewhart charts evaluate only the current time-point ($X_t$) without memory of prior states, they suffer from two major mathematical deficiencies:
1. **Low Power for Moderate Shifts:** A Shewhart chart requires a massive shift ($\ge 3\sigma$) to trigger rapid detection. For small-to-moderate shifts ($0.5\sigma$ to $1.5\sigma$), the average run length until detection ($\text{ARL}_1$) is excessively long.
2. **Extreme Sensitivity to Sample Size Variance:** In clinical applications where monthly sample volume $n_t$ fluctuates widely, Shewhart control limits fluctuate dramatically each month ($\pm 3\sqrt{p_0(1-p_0)/n_t}$), generating confounding visual artifacts and false alarms during low-volume intervals (Benneyan, 1998; Woodall, 2006).

### 4.2 Sequential Memory Charts: CUSUM and EWMA
To address the memoryless limitation of Shewhart charts, E. S. Page (1954) introduced the Cumulative Sum (CUSUM) chart, and S. W. Roberts (1959) introduced the Exponentially Weighted Moving Average (EWMA) chart.

The CUSUM scheme accumulates sequential deviations from a reference baseline, effectively implementing a sequential likelihood ratio test (Wald, 1947). For counted or binary data (such as resistant vs susceptible isolates), the counted data CUSUM (Lucas, 1982; Hawkins & Olwell, 1998) tracks the cumulative log-likelihood ratio:
$$S_t = \max\left(0, S_{t-1} + \ln\left[\frac{f(y_t \mid \theta_1)}{f(y_t \mid \theta_0)}\right]\right)$$
where $\theta_0$ is the in-control parameter, $\theta_1$ is the target out-of-control parameter, and an alarm is signaled as soon as $S_t \ge h$.

Because CUSUM integrates information sequentially across multiple time steps, it achieves the optimal minimal Average Run Length ($\text{ARL}_1$) for detecting a sustained shift of pre-specified magnitude among all sequential procedures with equivalent in-control run length ($\text{ARL}_0$) (Moustakides, 1986).

### 4.3 Woodall's Phase I vs Phase II Taxonomy in Healthcare
In his seminal review, William H. Woodall (2006) established the formal distinction between Phase I and Phase II surveillance in healthcare:
- **Phase I (Retrospective Calibration / Baseline Estimation):** A retrospective analysis of historical data collected over a fixed reference window ($T_{\text{cal}}$). The objective of Phase I is to assess process stability, identify and eliminate historical assignable causes (unrecognized outbreaks, laboratory artifacts), and accurately estimate the in-control baseline parameter ($p_0$ or $\lambda_0$).
- **Phase II (Prospective Surveillance / Online Monitoring):** The sequential, prospective evaluation of incoming new observations against control limits calibrated from the Phase I parameter estimates.

Woodall emphasized that virtually all theoretical properties of Phase II monitoring (including false-alarm rates and detection delay) strictly depend on the assumption that the Phase I process was in-control and that parameter estimation error is negligible. If Phase I data contain undetected step changes, trends, or extreme outliers, the resulting Phase II detector will be fatally miscalibrated.

---

## 5. CUSUM Applied to AMR and Nosocomial Surveillance

The application of SPC and CUSUM to hospital infection control dates back several decades, but its rigorous implementation in clinical microbiology has faced recurrent practical barriers.

### 5.1 Hospital Infection Control Applications
Morton et al. (2001) demonstrated the practical application of Shewhart $p$-charts and $c$-charts to monitor methicillin-resistant *Staphylococcus aureus* (MRSA) and surgical site infections across Australian hospitals. While establishing that SPC provided a structured, objective alternative to arbitrary monthly comparisons, Morton and colleagues noted that clinical staff struggled with variable monthly denominator counts and frequently misconstrued single data spikes as systemic failures.

Sellick et al. (2003) confirmed that implementing SPC charts reduced infection control staff investigation time by focusing clinical audits on genuine statistical out-of-control signals rather than random monthly fluctuations.

### 5.2 Righi et al. (2017) and MDR Bacteria Monitoring
In a landmark prospective hospital study, Righi, Amarsy, and colleagues (2017) applied tabular CUSUM control charts to monitor multidrug-resistant bacteria (including ESBL-producing *Enterobacteriaceae*, MRSA, and carbapenem-resistant *Pseudomonas aeruginosa*) across a French university hospital network over a 24-month prospective period.
- **Design:** Used historical monthly isolate counts from the preceding year to calculate baseline Poisson incidence rates ($\lambda_0$), establishing alerting thresholds calibrated to detect a 50% increase in monthly case counts.
- **Findings:** CUSUM successfully signaled 11 out of 14 clinically confirmed institutional outbreaks an average of 1.8 months earlier than traditional infection control review.
- **Unaddressed Deficiencies in Righi et al.:**
  1. *Unexamined Baseline:* The baseline period was assumed to be in-control a priori. No automated screening was conducted to ensure that the historical year did not itself harbor an unrecognized outbreak.
  2. *Poisson vs Binomial Formulation:* Tracking raw monthly counts ($\lambda_0$) rather than proportion of resistant isolates ($p_0$) conflated changes in clinical testing volume (e.g., opening of a new geriatric wing or increased blood culture ordering) with genuine biological shifts in pathogen resistance.
  3. *Absence of Quality Gating:* Facilities with low or missing monthly isolate volumes were handled via ad hoc manual exclusions without formal statistical gating.

---

## 6. Baseline Integrity, Calibration, and Data Quality

A critical conclusion of our literature synthesis is that the primary failure mode of prospective surveillance algorithms in clinical environments is **not** the mathematical formulation of the Phase II detector, but rather **the uncritical ingestion of flawed Phase I calibration data**.

### 6.1 The Phase I Baseline Contamination Problem
When historical calibration data are contaminated by an unrecognized step-shift, transient outbreak, or pre-existing upward trend:
1. **Parameter Inflation:** The pooled empirical resistance estimator:
   $$\hat{p}_0 = \frac{\sum_{t=1}^{T_{\text{cal}}} r_t}{\sum_{t=1}^{T_{\text{cal}}} n_t}$$
   is biased upwards ($\hat{p}_0 > p_0^{\text{true}}$).
2. **Signal Masking (Failure to Detect):** In Phase II monitoring, the log-likelihood increment:
   $$Z_t = r_t \ln\left(\frac{p_1}{p_0}\right) + (n_t - r_t)\ln\left(\frac{1 - p_1}{1 - p_0}\right)$$
   evaluates whether incoming observations deviate from $\hat{p}_0$. If $\hat{p}_0$ is artificially inflated, genuine post-calibration resistance increases fail to generate positive increments, causing extensive detection delays or complete non-detection (masking).
3. **Decreased Surveillance Sensitivity:** In Milestone 4 stress testing, un-gated CUSUM operating on contaminated baselines suffered severe sensitivity collapse, with post-calibration sensitivity dropping to 46.0% under month-3 contamination (and down to 10.0% in seed 13). In Milestone 6 benchmarks, un-screened CUSUM admitted 100% of contaminated baselines (Scenario 6), whereas Integrity-Gated CUSUM intercepted 100% of contaminated streams (0% coverage).

### 6.2 Structural Non-Stationarity in Clinical Microbiology
Real-world clinical microbiology data violate stationarity through multiple mechanisms (Limmathurotsakul et al., 2019; Diallo et al., 2020):
- **Diagnostic Stewardship Shifts:** Changes in hospital blood culturing protocols (e.g., introducing MALDI-TOF or rapid molecular testing) abruptly alter isolate counts.
- **Catchment and Referral Variations:** A laboratory may begin receiving referral specimens from a specialized oncology or burn unit, shifting baseline resistance upward without any change in community prevalence.
- **Interpretive Standard Revisions:** Transitioning between Clinical and Laboratory Standards Institute (CLSI, 2023) and European Committee on Antimicrobial Susceptibility Testing (EUCAST, 2023) guidelines alters minimum inhibitory concentration (MIC) interpretive breakpoints, generating artificial step-changes in reported binary resistance.

### 6.3 Empirical Verification: External NCBI BioSample Metadata Recovery
The vulnerability of observational data was directly verified in Milestone 7 of this research project:
- In an external dataset of 7,219 NCBI Meropenem AST records (`asts (2).csv`), metadata enrichment across the entire NCBI BioSample, SRA, and Pathogen Detection databases revealed that **0.00% (0 of 7,219 records)** possessed verified AST-testing laboratory provenance.
- Submitting organizations, sequencing centers, and sample collection agencies were frequently conflated with diagnostic testing facilities.
- Longitudinal records contained extreme reporting bursts (single-month surges of >2,000 isolates followed by months of zero data), unstandardized date precisions (year-only vs day-level), and mixed interpretive standards (CLSI vs EUCAST).
- This empirical reality definitively proved that **Phase II surveillance algorithms cannot be evaluated or deployed without automated Phase I data quality gating**.

---

## 7. Synthesis and Contextual Placement of AMR Sentinel

To establish clarity regarding the contributions of AMR Sentinel, the table below provides a direct comparison between established systems and AMR Sentinel.

### Table 1: Comprehensive Literature Comparison Matrix

| System / Study | Surveillance Level | Statistical Engine | Phase I Baseline Handling | Data Quality / Volume Gating | Primary Limitations | Relationship to AMR Sentinel |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WHO GLASS** (2015, 2020) | Global / National | Descriptive proportions with Wilson CIs | Static annual aggregation; no facility baselines | Self-reported completeness; exclusion of non-standard isolates | 12–24 month latency; insensitive to local outbreaks | Defines global priority pathogen-drug pairs; AMR Sentinel operates at the facility layer below GLASS |
| **WHONET / SaTScan** (1997, 2005) | Facility / Network | Space-time permutation scan statistics | Historical Poisson/Bernoulli distributions over sliding windows | Rule-based AST range checks and isolate deduplication | Requires spatial/ward coordinates; computationally heavy; no baseline stability gate | Operational predecessor for LIS integration; AMR Sentinel provides complementary sequential longitudinal monitoring |
| **ECDC EARS-Net** (2022) | European Regional / National | Aggregated proportions; GEE trend models | Annual country-level reference proportions | Centralized data cleaning; invasive blood/CSF isolates only | Annual reporting latency; masks intra-hospital outbreaks | Validates standardized AST protocols; illustrates macro temporal latency gap |
| **ICMR AMRSN** (2023) | National / Tertiary Network (India) | Network-pooled annual resistance proportions | Annual aggregation across 30+ tertiary centers | Standardized nodal lab SOPs; annual manual curation | Annual frequency; referral bias; high baseline rates (30–70%) invalidate fixed thresholds | Demonstrates the high-prevalence setting where fixed thresholds fail and localized baseline gating is mandatory |
| **Fixed Thresholding** (Conventional) | Facility / Regional | Static absolute threshold (e.g., alert if $r/n > 0.10$) | Single universal threshold; assumes homogeneous baseline | Often ignored; all counts evaluated equally | Permanent false alarms in high-prevalence labs; total blindness in low-prevalence labs | Primary baseline comparator in Milestone 2 & 6; empirically proven unviable under network heterogeneity |
| **Morton et al.** (2001) | Hospital / Ward | Shewhart $p$-charts and $c$-charts | Retrospective 12-month period assumed in-control | Visual inspection; manual outlier exclusion | Insensitive to small/moderate shifts; vulnerable to baseline contamination | Foundational proof of SPC in hospital infection control; AMR Sentinel advances from Shewhart to sequential CUSUM |
| **Righi et al.** (2017) | Hospital-wide | Tabular CUSUM on monthly MDR bacterial counts | Preceding 12-month period assumed stationary | Ad hoc exclusions; microbiological review | Poisson count model conflates volume surges with resistance shifts; assumes pristine baseline | Direct proof-of-concept for hospital CUSUM; AMR Sentinel addresses the unexamined baseline contamination gap |
| **AMR Sentinel** (Milestones 1–7) | Laboratory / Facility | Binomial CUSUM with log-likelihood increments ($\delta=0.10, h=8.0$) | Formal 3-state gate (`ACCEPTED`, `REVIEW`, `REJECTED`) with LR changepoint test and logistic trend screening | Calibration sample minimums ($N_{\text{cal}} \ge 100, T_{\text{min}} \ge 6$); missingness tracking; explicit monitoring coverage accounting | Requires sufficient monthly volume ($\ge 10$ isolates); requires 6–12 mo calibration; synthetic benchmark validation | Integrates sequential binomial CUSUM with formal Phase I baseline eligibility gating and coverage accounting |

### 7.1 Formal Contribution Classification

In accordance with scientific integrity guidelines, the contributions of AMR Sentinel are classified into four clear tiers:

- **Tier A: Established Prior Art (Not Claimed as Novel):**
  - The sequential Cumulative Sum (CUSUM) formulation (Page, 1954).
  - The Sequential Probability Ratio Test (SPRT) log-likelihood framework (Wald, 1947).
  - Fixed-threshold alerting in public health monitoring.
  - The general concept of applying control charts to hospital infection surveillance (Morton et al., 2001; Righi et al., 2017).
  - Likelihood ratio tests for single unknown changepoints in binomial sequences (Davies, 1987).

- **Tier B: Adaptation and Integration into AMR Context:**
  - Adapting the counted-data binomial CUSUM to laboratory-specific monthly antimicrobial susceptibility proportions ($r_t \sim \text{Binomial}(n_t, p_t)$).
  - Implementing an empirical pooled baseline estimator $\hat{p}_0 = \sum r_t / \sum n_t$ with robust numerical clamping to $[0.001, 0.999]$.
  - Automated integration of Phase I retrospective screening (screening for step-changes and monotonic trends) into a unified computational pipeline.

- **Tier C: Methodological Contribution of This Research:**
  - **Formal Decoupling of Baseline Eligibility from Detection:** Formally separating Phase I baseline eligibility assessment from Phase II sequential monitoring through a defined 3-state gate (`ACCEPTED`, `REVIEW`, `REJECTED`).
  - **Automated Monitoring Coverage Accounting:** Establishing *monitoring coverage fraction* (the proportion of facilities meeting rigorous data quality standards) as a co-primary performance metric alongside conditional sensitivity, overall sensitivity, and detection delay.
  - **Multi-Scenario Benchmark Framework:** Developing a rigorous 15-scenario synthetic evaluation benchmark spanning clean baselines, pre-existing trends, historical step-changes, variable sample volumes, observation sparsity, and seasonal surges, demonstrating that baseline-gated CUSUM eliminates false alarms on compromised data streams.

- **Tier D: Open Problems and Future Work (Not Claimed as Solved):**
  - Prospective clinical validation in live Hospital Information Systems (HIS) or Laboratory Information Systems (LIS).
  - Automated adaptive CUSUM tuning for dynamic, non-stationary baselines without complete recalibration.
  - Multivariate CUSUM integrating multidrug resistance co-occurrence patterns across co-administered antimicrobial classes.

---

## 8. References

The full bibliographic details for all citations in this review are preserved in the machine-readable repository file:  
[`experiments/results/milestone_8/references.bib`](file:///c:/Users/Administrator/Downloads/AMR%20Sentinel/experiments/results/milestone_8/references.bib).

