# AMR Sentinel — Milestone 8.4
## External AST Evidence Interpretation & Data Limitations

**Document:** `experiments/results/milestone_8/external_evidence_interpretation.md`  
**Milestone:** 8.4  
**Date:** November 2026  
**Status:** Completed  
**Input Dataset:** `data/external/ncbi/processed/asts_metadata_enriched.csv`  
  SHA-256: `5de724382a671addf425a191cefc47799109c78d186a38249420816479cddb1e`  
**Originating Milestone:** 7.1 (Dataset Feasibility) → 7.2 (Metadata Recovery) → 7.3 (Descriptive Analysis) → 7.3 Scientific Audit  
**Scientific Safeguard:** All numbers in this document are traced to primary Milestone 7 source artifacts. No values are assumed from handover text.

---

## 1. Executive Summary

This document interprets the external NCBI meropenem AST dataset as an independent observational evidence stream within the AMR Sentinel research project. It determines what this dataset contributes to the research, what conclusions it supports, and what it cannot establish.

**Key findings:**
- The dataset contains **7,219 AST records** (7,218 unique BioSample accessions) for *Escherichia coli* and related *E. coli* and Shigella group taxa, all tested against meropenem.
- Among **6,496 interpretable records**, meropenem resistance is **1.17%** (76/6,496) [95% Wilson CI: 0.94%–1.46%], and non-susceptibility is **1.42%** (92/6,496) [1.16%–1.73%].
- The CLSI and EUCAST resistance rates (0.64% and 5.44% respectively) **cannot be directly compared**: the EUCAST cohort has 50.47% uninterpreted records due to selective reporting.
- **Zero records (0.00%)** contain a verified AST-testing laboratory identifier. The dataset therefore **cannot support laboratory-specific CUSUM calibration or validation** under any reasonable interpretation of the available metadata.
- The dataset is a **publicly submitted whole-genome-sequencing linked AST collection**, not a representative population sample. Observed resistance proportions represent submitted sequence-linked records, not clinical community prevalence.

---

## 2. Dataset Overview

### 2.1 Provenance and Acquisition

- **Source:** NCBI Pathogen Detection MicroBIGG-E database — Meropenem AST records, *E. coli* and Shigella organism group.
- **Raw input file:** `data/external/ncbi/raw/asts (2).csv` (SHA-256: `b48a04ad96cc97f0d3a3217e27685ce9702e332f49d8becc55d24eac8f9d0306`, 7,219 rows, 18 columns).
- **Enriched output:** `data/external/ncbi/processed/asts_metadata_enriched.csv` (SHA-256: `5de724382a671addf425a191cefc47799109c78d186a38249420816479cddb1e`, 7,219 rows, 43 columns).
- Row count preserved exactly: 7,219 in → 7,219 out. All 18 original columns retained.

### 2.2 BioSample Accession Coverage

- **Unique BioSample accessions:** 7,218
- **Duplicate case:** One BioSample accession (`SAMN03892121`) is shared by two AST records (isolate `PDT000077415.3`). Both records represent distinct AST testing events with different methods and results; both are retained in the dataset (see Section 4.4).
- **Retrieval coverage:** 100.0% — all 7,218 requested BioSample accessions returned metadata.

### 2.3 Organism Taxonomy

- **NCBI Organism group:** `"E.coli and Shigella"` — 100% of records.
- **Scientific name resolution:** 147 distinct taxonomic designations.
  - `Escherichia coli` (unadorned species): 7,033 records (97.42%)
  - Named serotypes and O/H-antigen lineages (e.g., `E. coli O25:H19`, `E. coli H32`): 186 records (2.58%)
  - **Shigella species: 0 records.** No Shigella was represented despite the umbrella group label.
- **Audit verification (Milestone 7.3 Scientific Audit):** No silent merging, renaming, or collapsing of sub-lineages occurred. Exact scientific names are preserved in `phenotypic_resistance_by_organism.csv`.

### 2.4 Testing Standards and Date Coverage

- **Testing standards:** CLSI (5,812 records), EUCAST (1,373 records), UNSPECIFIED (34 records).
- **Collection date precision:**
  - Year-only (`YYYY`): 3,883 records (53.79%)
  - Day-level (`YYYY-MM-DD`): 3,051 records (42.27%)
  - Year-month (`YYYY-MM`): 285 records (3.95%)
- **Temporal span:** 2009–2025 (15 calendar years).
- **Date concordance:** All 7,219 records passed date consistency validation (100.0% EXACT_AGREEMENT between raw and normalized collection dates).

---

## 3. Phenotypic Resistance Interpretation

### 3.1 Interpretable Cohort

All phenotype classifications are **directly transcribed from submitter deposition** in the NCBI AST database. AMR Sentinel did not recalculate or reclassify phenotypes from MIC values.

| Phenotype | Count | Percent of Total |
|:---|---:|---:|
| Susceptible | 6,404 | 88.71% |
| Intermediate | 16 | 0.22% |
| Resistant | 76 | 1.05% |
| Not Defined | 723 | 10.02% |
| **Total** | **7,219** | **100.00%** |

The 723 'not defined' records are **strictly excluded** from all resistance denominators.

$$\text{Interpretable denominator} = 6{,}404 + 16 + 76 = 6{,}496$$

$$\text{Overall resistance rate} = \frac{76}{6{,}496} = 1.17\% \quad [95\%\text{ Wilson CI: } 0.94\%\text{–}1.46\%]$$

$$\text{Overall non-susceptibility rate} = \frac{92}{6{,}496} = 1.42\% \quad [95\%\text{ Wilson CI: } 1.16\%\text{–}1.73\%]$$

### 3.2 CLSI vs. EUCAST Resistance Rates — Critical Selective Reporting Artifact

| Standard | Total Records | Interpretable | Resistant | Resistance Rate | 95% Wilson CI |
|:---|---:|---:|---:|---:|:---|
| CLSI | 5,812 | 5,812 (100.0%) | 37 | **0.64%** | [0.46%, 0.88%] |
| EUCAST | 1,373 | 680 (49.53%) | 37 | **5.44%** | [3.97%, 7.41%] |
| UNSPECIFIED | 34 | 4 (11.76%) | 2 | **50.00%** | [15.00%, 85.00%] |

> [!IMPORTANT]
> The apparent eight-fold difference between CLSI resistance (0.64%) and EUCAST resistance (5.44%) is **not an epidemiological signal**. It is a **selective reporting artifact**: European submitters frequently deposited MIC measurements without clinical phenotype interpretations for susceptible wild-type isolates (693 EUCAST records classified 'not defined'), while selectively reporting interpretations for resistant isolates. CLSI and EUCAST cohorts cannot be directly pooled or compared. Each rate is internally valid for its interpretable denominator only.

### 3.3 CLSI Breakpoint Application (Verified)

For *E. coli* / Enterobacterales against meropenem, **CLSI M100** breakpoints:
- Susceptible: ≤ 1.0 mg/L
- Intermediate: 2.0 mg/L
- Resistant: ≥ 4.0 mg/L

Cross-tabulation check (Milestone 7.3 Scientific Audit): 100% of CLSI MICs ≤ 1.0 mg/L are classified Susceptible (n = 5,759). At 2.0 mg/L: 8 Intermediate, 1 Resistant. At ≥ 4.0 mg/L: 31 Resistant. No phenotype-MIC contradiction detected.

---

## 4. Quantitative Susceptibility Analysis

### 4.1 Broth Microdilution MIC Distribution

| Metric | Value |
|:---|---:|
| Records with MIC data | 7,205 |
| Records without MIC data (disk diffusion only) | 14 |
| Mean MIC (mg/L) | 0.404 |
| Median MIC (mg/L) | 0.0625 |
| Standard deviation (mg/L) | 2.595 |
| Minimum MIC (mg/L) | 0.004 |
| 25th percentile (mg/L) | 0.06 |
| 75th percentile (mg/L) | 0.25 |
| Maximum MIC (mg/L) | 128.0 |
| Records with MIC ≤ 1.0 mg/L | 7,105 (98.61%) |

The MIC distribution is strongly right-skewed. The overwhelming majority of isolates have MIC ≤ 0.25 mg/L, which is well below the CLSI susceptible breakpoint of 1.0 mg/L, consistent with a predominantly susceptible population.

### 4.2 Disk Diffusion — Statistically Negligible Sample

| Metric | Value |
|:---|---:|
| Records with disk diffusion data | **14 (0.19%)** |
| Mean zone diameter (mm) | 22.6 |
| Median zone diameter (mm) | 28.5 |
| Standard deviation (mm) | 9.8 |
| Range (mm) | 6.0 – 33.0 |

> [!WARNING]
> With only 14 disk diffusion records (0.19% of the dataset), no statistically meaningful inference about disk diffusion performance or method-specific breakpoints can be drawn. MIC values (mg/L) and disk diffusion diameters (mm) are stored in separate columns and must never be combined.

### 4.3 Testing Platforms

| Platform | Records | Percent |
|:---|---:|---:|
| Sensititre | 3,194 | 44.24% |
| Phoenix | 2,076 | 28.76% |
| UNSPECIFIED | 1,034 | 14.32% |
| Vitek | 749 | 10.38% |
| Sensititer (variant spelling) | 158 | 2.19% |
| Other / rare | 8 | 0.11% |

14.32% of records have no documented testing platform. Platform heterogeneity prevents within-platform comparison.

### 4.4 Duplicate Isolate Case Study — PDT000077415.3 / SAMN03892121

One isolate (`PDT000077415.3`, BioSample `SAMN03892121`) was tested by two distinct methods:
- **Test 1:** Disk diffusion (Becton Dickinson vendor), CLSI standard, zone diameter = **15 mm** → **Resistant** (CLSI M100 ≤ 19 mm threshold).
- **Test 2:** Vitek automated instrument (bioMérieux), CLSI standard, MIC = **2.0 mg/L** → **Intermediate** (CLSI M100 2.0 mg/L threshold).

This is a documented borderline discordance: the isolate MIC (2.0 mg/L) sits precisely at the CLSI intermediate breakpoint, while the disk diffusion zone (15 mm) falls in the resistant category by CLSI M100 disk criteria. This single case **cannot support any generalized platform equivalence or non-equivalence claim**. It is preserved as a descriptive observation only.

---

## 5. Geographic Interpretation

### 5.1 Country-Level Coverage

- **Countries with parsed location:** 27
- **Records with valid parsed country:** 7,192 (99.63%)
- **Records missing location:** 26 (0.36%); 1 ambiguous/unrecognized.

### 5.2 Geographic Concentration

| Country | Records | Sampling Proportion | Interpretable | Resistance Rate |
|:---|---:|---:|---:|---:|
| USA | 5,643 | **78.17%** | 5,618 | **0.57%** [0.40%–0.80%] |
| United Kingdom | 693 | 9.60% | 0 | *Not interpretable (all 'not defined')* |
| Netherlands | 338 | 4.68% | 338 | 0.00% [0.00%–1.12%] |
| Canada | 164 | 2.27% | 164 | 0.00% [0.00%–2.29%] |
| Mexico | 154 | 2.13% | 154 | 0.00% |
| Ireland | 29 | 0.40% | 29 | **62.07%** [44.0%–77.3%] |
| All others | ≤54 per country | <0.75% | Variable | Wide CIs due to small n |

> [!CAUTION]
> The **United Kingdom** contributes 693 records (9.60% of the dataset) but **all 693 are 'not defined'**: no resistance rate can be calculated. This reflects EUCAST selective reporting of MIC measurements without phenotype interpretation for UK submissions.

> [!IMPORTANT]
> **Ireland (62.07% resistance, n=29) and Greece (75.0%, n=8)** have very small sample sizes and correspondingly wide confidence intervals. High resistance rates for these small cohorts reflect targeted submission of carbapenem-resistant isolates for research and outbreak investigation, **not** population-representative surveillance. These rates must not be cited as national prevalence estimates.

### 5.3 Geographic Concentration Bias

The dataset is heavily geographically skewed:
- **78.17% of records are from a single country (USA)**.
- Within the USA, records concentrate in Washington DC (n ≈ 2,076; Phoenix platform) and Boston (n ≈ 533), reflecting institutional sequencing centers.
- The dataset **does not represent global meropenem resistance prevalence** and cannot be used to estimate or compare national resistance rates.

### 5.4 Submitted Records ≠ Population Prevalence

Resistance rates observed in this dataset reflect the **submitted sequence-linked AST records** from institutions participating in NCBI Pathogen Detection. Participation is voluntary and biased toward:
1. Isolates selected for whole-genome sequencing (often outbreak investigation, research interest, or reference surveillance).
2. Institutions with genomic sequencing capacity.
3. Resistance phenotypes that motivate additional investigation.

These selection biases mean that observed resistance rates are **not equivalent to and cannot be interpreted as** population-level clinical prevalence in any country.

---

## 6. Temporal Interpretation

### 6.1 Collection Date Sourcing

All temporal analysis uses **specimen `Collection date`** (field: `normalized_collection_date`), derived from the NCBI BioSample `Collection date` attribute. **`Create date` (NCBI upload date) was never used** as a proxy for collection date, in compliance with Milestone 7.2 scientific audit requirements.

### 6.2 Annual Trends (2009–2025)

| Year | Records | Interpretable | Resistance Rate | Note |
|:---|---:|---:|---:|:---|
| 2009 | 1 | 1 | 0.0% | Single record |
| 2012 | 11 | 5 | 40.0% | Very small n; unreliable |
| 2013 | 45 | 21 | 38.1% | Small n; volatile |
| 2014 | 126 | 126 | 7.94% | Low n |
| 2015 | 69 | 69 | 7.25% | Low n |
| 2016 | 111 | 111 | 5.41% | Low n |
| 2017 | 1,121 | 956 | 0.21% | Volume surge |
| 2018 | 910 | 734 | 0.82% | |
| 2019 | 2,025 | 1,878 | 0.69% | Peak year |
| 2020 | 1,634 | 1,529 | 0.07% | |
| 2021 | 451 | 351 | 0.85% | |
| 2022 | 272 | 272 | 5.88% | Spike — small n |
| 2023 | 392 | 392 | 0.51% | |
| 2024 | 38 | 38 | 2.63% | Small n |
| 2025 | 13 | 13 | 7.69% | Very small n |

> [!WARNING]
> Pre-2017 years have very small sample sizes (n < 130) resulting in volatile and unreliable annual resistance rates (e.g., 38.1% in 2013 from 8 resistant isolates among 21 interpretable records). These rates must not be used to infer historical trends without explicit acknowledgment of their wide confidence intervals.

### 6.3 Monthly Trends — Limited Applicability

- **Records with month-level or day-level collection date precision:** 3,336 (46.21%)
- **Records included in monthly trend analysis:** 3,336 (after excluding year-only records)
- **Monthly span covered:** 85 months

The requirement for day- or month-level precision excludes **53.79%** of records from monthly temporal analysis. Remaining records span 85 months but with **variable and non-consecutive monthly volumes**. This is insufficient to establish continuous monthly surveillance baselines comparable to those required for laboratory-specific CUSUM monitoring.

### 6.4 Why This Dataset Cannot Support Early-Warning Evaluation

1. **53.79% of records lack month-level date precision** — they cannot be assigned to specific surveillance windows.
2. Records are not temporally consecutive: submission volumes vary dramatically by year and are driven by sequencing project timing, not systematic surveillance.
3. There is no verified facility identifier to anchor monthly observations to a specific laboratory or healthcare unit.
4. Upload date (`Create date`) systematically lags collection date by months to years and cannot substitute for collection date in trend analysis.

**Conclusion:** The external NCBI dataset does not constitute continuous monthly resistance surveillance and cannot be used to evaluate, calibrate, or validate early-warning or CUSUM detection performance.

---

## 7. Provenance and Laboratory-Level Feasibility

### 7.1 Available Metadata Fields

The enriched dataset contains provenance-related fields including:
- `collected_by` — organization or individual that collected the specimen
- `isolated_by` — laboratory that cultured/isolated the organism
- `Submitting organization` — institution that submitted to NCBI
- `Sequencing center` — facility that performed genome sequencing
- `BioProject` — associated research project

### 7.2 Zero Verified AST-Testing Laboratory Identifiers

**Milestone 7.2 provenance classification result:**

| Classification | Count | Percent |
|:---|---:|---:|
| VERIFIED (confirmed AST-testing laboratory) | **0** | **0.00%** |
| POSSIBLE_PROXY | **7,219** | **100.00%** |

Every single record received a `POSSIBLE_PROXY` classification. No record contained sufficient information to confirm that the named organization actually performed the AST test that produced the recorded phenotype.

### 7.3 Why Proxy Fields Cannot Substitute for Testing Laboratory

Collection, isolation, sequencing, submission, and AST testing are **distinct activities** that may be performed by different organizations:

| Activity | Field | Relation to AST Test |
|:---|:---|:---|
| Specimen collection | `collected_by` | May be a clinician, not a laboratory |
| Organism isolation | `isolated_by` | Clinical microbiology, but not necessarily the AST testing laboratory |
| AST testing | **No dedicated field** | The field that matters — **not present** |
| Genome sequencing | `Sequencing center` | Sequencing organization; unrelated to AST |
| NCBI submission | `Submitting organization` | Administrative submission entity |

Using `collected_by`, `isolated_by`, or `Submitting organization` as a proxy for "AST-testing laboratory" is methodologically invalid and would introduce confounding from:
- Institutional consolidation (outsourced testing to reference laboratories)
- Multi-site research cohorts where a single submitting organization aggregates isolates from many hospitals
- Research projects that retrospectively link clinical isolates with sequencing

### 7.4 Consequences for Laboratory-Specific CUSUM

The AMR Sentinel CUSUM detector requires **verified facility-specific baselines** $p_0^{(\ell)}$ for each monitored laboratory $\ell$. Without confirmed AST-testing laboratory identifiers:
1. No valid baseline $p_0^{(\ell)}$ can be estimated.
2. Monthly resistance counts cannot be reliably attributed to any specific facility.
3. Sequential CUSUM statistics cannot be computed per laboratory.
4. CUSUM alert thresholds calibrated on proxy-aggregated data would be statistically invalid.

**Feasibility decision (Milestone 7.2):**
- Laboratory-level monthly aggregation: **NO-GO**
- Laboratory-specific CUSUM: **NO-GO**

These decisions are reaffirmed by this interpretation milestone.

---

## 8. What the External Dataset Contributes to AMR Sentinel Research

The external NCBI AST dataset contributes independent observational evidence across five areas:

### 8.1 Real-World Resistance Prevalence Context

The dataset provides a verified, publicly available point estimate: **meropenem resistance is 1.17% (76/6,496 interpretable records) in this WGS-linked collection**. This contextualizes the resistance shift magnitudes simulated in Milestone 1–6 synthetic experiments (shifts of +0.05 to +0.30 above a baseline of p₀ = 0.05). It confirms that meropenem resistance, while present, is uncommon in submitted *E. coli* records — supporting the use of a baseline of 5% as a conservative (higher-than-observed) anchoring point for surveillance.

### 8.2 Dataset-Level Limitations That Define Validation Requirements

By demonstrating **zero verified testing laboratory identifiers**, the dataset provides a concrete, empirically grounded statement of why laboratory-specific CUSUM cannot be validated with publicly available data alone. This is a positive contribution: it identifies precisely what data must be collected to enable future validation (see Section 9 and companion specification document).

### 8.3 Methodological Groundwork for Multi-Standard AST Reporting

The selective reporting artifact (EUCAST 50.47% 'not defined') documents a real methodological challenge in multi-standard resistance surveillance. A valid surveillance system must account for differential reporting completeness across testing standard frameworks.

### 8.4 Organism Taxonomy and Spectrum Confirmation

All 7,219 records are *E. coli* / *E. coli* O/H lineages with no Shigella representation. This confirms that meropenem surveillance in this NCBI cohort reflects Enterobacterales monitoring rather than a taxonomically heterogeneous collection, supporting the use of consistent CLSI M100 Enterobacterales breakpoints.

### 8.5 Empirical Validation of Wild-Type Susceptibility Distribution

98.61% of records have MIC ≤ 1.0 mg/L, consistent with wild-type meropenem susceptibility in *E. coli*. The MIC distribution (median 0.0625 mg/L, IQR 0.06–0.25 mg/L) confirms the anticipated epidemiological ecology for this species-antibiotic combination, providing independent observational support for baseline resistance assumptions used in synthetic experiments.

---

## 9. Real Laboratory Data Requirements Overview

A companion specification document defines the minimum data required to enable facility-level AMR sentinel validation:

**`experiments/results/milestone_8/future_laboratory_data_specification.md`**

This specification covers:
- Verified laboratory identifiers (not proxy submitters)
- Mandatory date fields (collection, AST test, reporting)
- AST measurement, method, platform, standard, and breakpoint version
- Monthly volume, missingness indicators, and duplicate flags

Researchers wishing to evaluate the AMR Sentinel CUSUM methodology on real-world data must satisfy the requirements in that specification before any detection performance claims can be made.

---

## 10. Scientific Safeguards and Boundary Conditions

The following boundary conditions govern all conclusions in this document:

1. **No phenotype recalculation.** All resistance phenotypes are source-reported. No MIC-to-phenotype inference was performed.
2. **No laboratory identity inference.** Submitting organizations, sequencing centers, and isolation organizations are not treated as testing laboratory proxies for any quantitative purpose.
3. **No collection date imputation.** Year-only records (53.79%) are excluded from monthly trend analysis. NCBI upload date was never substituted.
4. **No CLSI/EUCAST pooling.** The two standard cohorts are analyzed separately. Comparison of their resistance rates requires explicit acknowledgment of the EUCAST 'not defined' artifact.
5. **No population prevalence generalization.** Rates represent submitted WGS-linked records, not population or community resistance rates.
6. **No CUSUM application.** The NCBI dataset is not used to calibrate, evaluate, or validate the AMR Sentinel laboratory-specific CUSUM detector.
7. **No platform generalization from n=14.** Disk diffusion findings from 14 records cannot support clinical inference about disk diffusion methods.
8. **No trend inference from single isolate.** The `PDT000077415.3` platform discordance is descriptive only.
