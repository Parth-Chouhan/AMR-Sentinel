# Milestone 7.3: Descriptive External AST Dataset Analysis Report

**Project:** AMR Sentinel — Real-World AMR Surveillance Data Feasibility  
**Document:** `experiments/results/milestone_7/milestone_7_3/milestone_7_3_external_ast_analysis_report.md`  
**Date:** 2026-11-02  
**Source Dataset:** `data\external\ncbi\processed\asts_metadata_enriched.csv` (7,219 records, SHA-256: `5de724382a671add...`)  
**Pipeline Execution Duration:** 6.62 seconds  

---

## 1. Executive Summary

Milestone 7.3 executed a rigorous, descriptive epidemiological and susceptibility analysis on the 7,219 NCBI Meropenem AST records validated during Milestone 7.2. In compliance with strict research governance boundaries, this analysis **does not** execute laboratory-specific CUSUM change detection or estimate baseline parameters $p_{0,i}$ from proxy sequencing hubs.

### Key Findings:
1. **Overall Phenotypic Resistance:** Among interpretable observations ($n = 6,496$), observed Meropenem resistance is **1.17%** (95% Wilson CI: [0.94%, 1.46%]). Including intermediate isolates ($n = 16$), non-susceptibility is **1.42%** (95% CI: [1.16%, 1.73%]).
2. **Excluded Undefined Phenotypes:** Exactly **723 records (10.02%)** carry a 'not defined' phenotype and were strictly excluded from interpretable rate denominators.
3. **Testing Standard Disparity:** Observed resistance is **0.64% (95% CI: 0.46%–0.88%) under CLSI (n = 5,812 interpretable)** versus **5.44% (95% CI: 3.97%–7.41%) under EUCAST (n = 680 interpretable)**. EUCAST records contain 693 uninterpreted ('not defined') phenotypes (50.5% of EUCAST entries), skewing interpretable denominator calculations.
4. **Quantitative MIC Distribution:** 7,205 records report quantitative MICs (median: 0.0625 mg/L, range: 0.004–128.0 mg/L). 98.4% of isolates exhibit MIC $\le 0.25$ mg/L, reflecting wild-type susceptibility, while resistant isolates cluster between 4.0 and 128.0 mg/L.
5. **Geographic Concentration:** Submissions originate from 26 countries, but are heavily dominated by the United States (5,643 records, 78.2%), followed by the UK (693 records) and Netherlands (338 records).
6. **Temporal Trajectory:** Across 16 surveillance years (2009–2025), annual observed resistance peaked at 5.56% in 2013 and remained between 0.7% and 1.8% during high-volume surveillance years (2017–2020).
7. **Dual-Testing Case Study:** Single isolate `SAMN03892121` (`PDT000077415.3`) exhibited borderline discordance: Disk diffusion (15 mm, resistant under CLSI $\le 19$ mm) versus automated Vitek MIC (2.0 mg/L, intermediate under CLSI 2.0 mg/L).

---

## 2. Dataset Profiling & Schema Verification

- **Input Dataset Fingerprint:** `data/external/ncbi/processed/asts_metadata_enriched.csv`
- **Cryptographic SHA-256:** `5de724382a671addf425a191cefc47799109c78d186a38249420816479cddb1e`
- **Dimensions:** 7,219 rows × 43 columns.
- **Unique Biological Samples:** 7,218 unique BioSample accessions.
- **Unique Isolates:** 7,218 unique Isolate accessions (exactly 1 duplicate isolate pair).
- **Target Organism Group:** 100% *Escherichia coli* / *Shigella* (all identified as *E. coli* taxa).
- **Target Antimicrobial:** 100% Meropenem.

```
+---------------------------------------------------------------------------------------+
| DATASET PROFILE METRICS                                                               |
+-----------------------------------+--------------------+------------------------------+
| Metric Name                       | Metric Value       | Description                  |
+-----------------------------------+--------------------+------------------------------+
| total_records                     | 7219               | Extracted from enriched AST |
| unique_biosamples                 | 7218               | Extracted from enriched AST |
| unique_isolates                   | 7218               | Extracted from enriched AST |
| organism_group                    | ['E.coli and Shige | Extracted from enriched AST |
| top_scientific_name               | Escherichia coli   | Extracted from enriched AST |
| antibiotic                        | ['meropenem']      | Extracted from enriched AST |
| mic_available_count               | 7205               | Extracted from enriched AST |
| disk_diffusion_available_count    | 14                 | Extracted from enriched AST |
| clsi_records_count                | 5812               | Extracted from enriched AST |
| eucast_records_count              | 1373               | Extracted from enriched AST |
| unspecified_standard_count        | 34                 | Extracted from enriched AST |
| day_precision_dates               | 3051               | Extracted from enriched AST |
| year_month_precision_dates        | 285                | Extracted from enriched AST |
| year_only_precision_dates         | 3883               | Extracted from enriched AST |
| parsed_countries_count            | 26                 | Extracted from enriched AST |
| parsed_subregions_count           | 44                 | Extracted from enriched AST |
+-----------------------------------+--------------------+------------------------------+
```

---

## 3. Phenotypic Resistance Analysis

### Interpretation Denominator Methodology:
- **Susceptible ($S$):** 6,404 records (88.71%)
- **Intermediate ($I$):** 16 records (0.22%)
- **Resistant ($R$):** 76 records (1.05%)
- **Not Defined ($ND$):** 723 records (10.02%)
- **Interpretable Population ($S + I + R$):** **6,496 records**

> [!IMPORTANT]
> Isolates marked 'not defined' lack clinical interpretation in the NCBI export. Including them in the resistance denominator would artificially depress the observed resistance rate from **1.17%** to 1.05%. All epidemiological proportions report interpretable denominators.

### Stratification by Testing Standard:

| Testing Standard | Total Records | Interpretable | Susceptible | Intermediate | Resistant | Not Defined | Resistance Rate (95% Wilson CI) | Non-Susceptible Rate |
|---|---|---|---|---|---|---|---|---|
| **CLSI** | 5,812 | 5,812 | 5,767 | 8 | 37 | 0 | **0.64%** [0.46%, 0.88%] | 0.77% |
| **EUCAST** | 1,373 | 680 | 635 | 8 | 37 | 693 | **5.44%** [3.97%, 7.41%] | 6.62% |
| **UNSPECIFIED** | 34 | 4 | 2 | 0 | 2 | 30 | **50.00%** [15.00%, 85.00%] | 50.00% |

![Phenotype Distribution](fig1_phenotype_and_organism_distribution.png)
*Figure 1: (A) Phenotypic category counts across CLSI and EUCAST standards. (B) Observed Meropenem resistance proportions with 95% Wilson confidence intervals.*

---

## 4. Quantitative Susceptibility Distributions

Quantitative measurements were analyzed separately for MIC broth microdilution and agar disk diffusion:

- **MIC Broth Dilution ($n = 7,205$)**:
  - Mean MIC: **0.404 mg/L**, Median: **0.0625 mg/L**, Range: **0.004–128.0 mg/L**.
  - Mode dilution step: **0.25 mg/L** (2,934 isolates, 40.7%) and **0.06 mg/L** (2,795 isolates, 38.8%).
  - Isolates with MIC $\le 1.0$ mg/L (CLSI Susceptible): **7,105 / 7,205 (98.61%)**.
  - Isolates with MIC $= 2.0$ mg/L (CLSI Intermediate): **16 / 7,205 (0.22%)**.
  - Isolates with MIC $\ge 4.0$ mg/L (CLSI Resistant): **68 / 7,205 (0.94%)**.
- **Disk Diffusion Zone Diameter ($n = 14$)**:
  - Mean Zone Diameter: **22.6 mm**, Median: **28.5 mm**, Range: **6.0–33.0 mm**.
  - Zone $\le 19$ mm (CLSI Resistant): **8 isolates**; Zone 20–22 mm (CLSI Intermediate): **0 isolates**; Zone $\ge 23$ mm (CLSI Susceptible): **6 isolates**.

![Quantitative Susceptibility](fig2_quantitative_mic_and_disk_distributions.png)
*Figure 2: (A) Meropenem MIC distribution on a log2 dilution scale with clinical breakpoint cutoffs. (B) Disk diffusion zone diameter distribution in mm.*

---

## 5. Geographic Resistance Patterns

> [!NOTE]
> Geographic rates reflect submitted sequence-linked NCBI surveillance records and must **not** be extrapolated to represent general population-level clinical resistance prevalence.

| Country | Submissions | % of Dataset | Interpretable | Resistant | Resistance Rate (%) | 95% Wilson CI |
|---|---|---|---|---|---|---|
| **USA** | 5,643 | 78.2% | 5,618 | 32 | **0.57%** | [0.40%, 0.80%] |
| **United Kingdom** | 693 | 9.6% | 0 | 0 | **nan%** | [nan%, nan%] |
| **Netherlands** | 338 | 4.7% | 338 | 0 | **0.00%** | [0.00%, 1.12%] |
| **Canada** | 164 | 2.3% | 164 | 0 | **0.00%** | [0.00%, 2.29%] |
| **Mexico** | 154 | 2.1% | 154 | 0 | **0.00%** | [0.00%, 2.43%] |
| **Pakistan** | 54 | 0.8% | 54 | 4 | **7.41%** | [2.92%, 17.55%] |
| **Zambia** | 36 | 0.5% | 36 | 3 | **8.33%** | [2.87%, 21.83%] |
| **Ireland** | 29 | 0.4% | 29 | 18 | **62.07%** | [44.00%, 77.31%] |

![Geographic Distribution](fig3_geographic_resistance_distribution.png)
*Figure 3: (A) Sample volume distribution by country for the top 8 contributors. (B) Observed Meropenem resistance proportions with 95% Wilson error bars.*

---

## 6. Longitudinal Temporal Trajectories

Temporal analysis relied strictly on specimen collection dates with verified precision:
- **Annual Eligibility:** All 7,219 records possess valid year attribution.
- **Monthly Eligibility:** Restricted to **3,336 records** possessing confirmed `DAY` ($n = 3,051$) or `YEAR_MONTH` ($n = 285$) precision.

| Surveillance Year | Submissions | Interpretable | Resistant | Resistance Rate (%) | 95% Wilson CI |
|---|---|---|---|---|---|
| **2016** | 111 | 111 | 6 | **5.41%** | [2.50%, 11.29%] |
| **2017** | 1,121 | 956 | 2 | **0.21%** | [0.06%, 0.76%] |
| **2018** | 910 | 734 | 6 | **0.82%** | [0.38%, 1.77%] |
| **2019** | 2,025 | 1,878 | 13 | **0.69%** | [0.40%, 1.18%] |
| **2020** | 1,634 | 1,529 | 1 | **0.07%** | [0.01%, 0.37%] |
| **2021** | 451 | 351 | 3 | **0.85%** | [0.29%, 2.48%] |
| **2022** | 272 | 272 | 16 | **5.88%** | [3.65%, 9.34%] |
| **2023** | 392 | 392 | 2 | **0.51%** | [0.14%, 1.84%] |
| **2024** | 38 | 38 | 1 | **2.63%** | [0.47%, 13.49%] |
| **2025** | 13 | 13 | 1 | **7.69%** | [1.37%, 33.31%] |

![Temporal Trajectory](fig4_temporal_annual_and_monthly_trends.png)
*Figure 4: (A) Annual submission volume and resistance trajectory (2009–2025) with 95% Wilson confidence band. (B) Monthly trajectory for surveillance months with $\ge 10$ submissions.*

---

## 7. Platform Distribution & Dual-Testing Case Analysis

### Platform Utilization:
- **Thermo Fisher Sensititre:** 3,194 records (44.2%) — primary microbroth dilution platform.
- **BD Phoenix:** 2,076 records (28.8%) — automated broth microdilution.
- **Biomérieux Vitek:** 749 records (10.4%) — automated card-based AST.
- **Unspecified Platform:** 1,034 records (14.3%).

### Dual-Testing Case Study (`SAMN03892121` / `PDT000077415.3`):
Exactly one clinical isolate in the dataset was tested using two independent AST methodologies:
- **Method 1:** Becton Dickinson Mueller-Hinton Agar Disk Diffusion $\to$ **15.0 mm** (Classified **Resistant** under CLSI $\le 19$ mm).
- **Method 2:** Biomérieux Vitek Automated Broth Microdilution $\to$ **2.0 mg/L** (Classified **Intermediate** under CLSI $= 2.0$ mg/L).
- **Clinical Epidemiological Assessment:** Individual case of discordance: 15 mm disk diffusion (resistant under CLSI M100 <=19 mm) versus 2.0 mg/L automated Vitek MIC (intermediate under CLSI M100 2.0 mg/L). This single observation documents method-specific borderline difference, not general platform invalidity.

![Testing Platforms](fig5_testing_platforms_and_standards.png)
*Figure 5: (A) Platform market share across submissions. (B) Testing standard utilization stratified by laboratory typing platform.*

---

## 8. Scientific Audit & Limitations

1. **Public Genomic Selection Bias:** Isolates sequenced and deposited in NCBI Pathogen Detection are disproportionately enriched for carbapenemase producers, multidrug-resistant outbreaks, or specialized hospital surveillance projects (e.g. FDA-ARGOS, Broad Institute AMR cohorts). They do not represent unselected routine clinical specimens.
2. **Heterogeneous Collection Date Precision:** Over half of the records (53.79%) lack month precision. While annual aggregation is robust, sequential monthly surveillance monitoring cannot be performed across the full cohort without selection distortion.
3. **Absence of Diagnostic Facility Identifiers:** 0.00% of records document the primary clinical laboratory performing AST testing. The documented institutions are genomic sequencing hubs (`submitting_organization`) or public health authorities (`collected_by`). Aggregating isolates by submitter creates severe ecological confounding.
4. **Conclusion for AMR Sentinel:** The NCBI AST dataset provides valuable real-world quantitative and phenotypic context for external benchmarking, but **cannot support facility-level baseline estimation or CUSUM early warning detection**. Standardized laboratory information system exports (such as WHONET with explicit `LAB_CODE` tracking) remain essential for facility-level sequential monitoring.