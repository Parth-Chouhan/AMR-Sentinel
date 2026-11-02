# NCBI BioSample Metadata Recovery Report (Milestone 7.2)

**Project:** AMR Sentinel — Real-World AMR Surveillance Data Feasibility  
**Document:** `experiments/results/milestone_7/ncbi_metadata_recovery_report.md`  
**Date:** 2026-11-02  
**Source Dataset:** `data\external\ncbi\raw\asts (2).csv` (7,219 records, SHA-256: `b48a04ad96cc97f0...`)  
**Enriched Output:** `data\external\ncbi\processed\asts_metadata_enriched.csv` (7,219 records, SHA-256: `5de724382a671add...`)  
**Execution Duration:** 4.86 seconds  

---

## 1. Executive Summary & Feasibility Verdicts

This investigation assessed whether metadata recovered from NCBI BioSample, BioProject, and SRA records can establish a reliable, laboratory-specific identifier and collection timeline for real-world AMR surveillance.

### Final Feasibility Decisions:

| Surveillance Domain | Recommendation | Key Findings & Evidence |
|---|---|---|
| **1. Isolate-level AST processing** | **GO (UNCONDITIONAL)** | High quality: 7,219 isolate records with quantitative MIC / disk diffusion and harmonized AST phenotypes. |
| **2. Collection-date temporal analysis** | **CONDITIONAL GO** | High date consistency between AST and BioSample (100.0%), but 53.8% of records provide only year precision (`YYYY`), limiting monthly surveillance resolution without sub-annual filtering. |
| **3. Geographic surveillance analysis** | **GO (UNCONDITIONAL)** | Valid country/state location metadata recovered for 99.6% of records, supporting regional AMR surveillance. |
| **4. Laboratory-level monthly aggregation** | **NO-GO** | **Zero records (0 / 7,219, 0.0%) contain a verified AST-testing laboratory identifier**. Using proxy institutions introduces severe ecological fallacy and confounding. |
| **5. Laboratory-specific CUSUM evaluation** | **NO-GO** | Baseline integrity screening and sequential CUSUM require facility-specific monthly counts $(r_{it}, n_{it})$. Using proxy submitting centers creates severe confounding between sequencing hubs and primary microbiology laboratories. |

---

## 2. Input Dataset Audit & Fingerprints

- **Input File**: `data\external\ncbi\raw\asts (2).csv`
- **Input SHA-256**: `b48a04ad96cc97f0d3a3217e27685ce9702e332f49d8becc55d24eac8f9d0306`
- **Input Dimensions**: 7,219 rows × 18 columns.
- **Unique BioSample Accessions**: 7,218 unique accessions.
- **Duplicate Keys**: Exactly 1 duplicate BioSample/Isolate pair: `SAMN03892121` (`PDT000077415.3`).
  - *Audit Finding*: This duplicate represents dual AST testing methods on the same clinical isolate: Disk diffusion (15 mm, Becton Dickinson -> 'resistant') and Vitek MIC (2.0 mg/L, Biomerieux -> 'intermediate').
- **Row Preservation**: Exactly 7,219 rows preserved (VERIFIED).
- **Original Columns**: All 18 original columns preserved unmodified (VERIFIED).
- **Phenotype Distribution**:
  - `susceptible`: 6,404 (88.71%)
  - `not defined`: 723 (10.02%)
  - `resistant`: 76 (1.05%)
  - `intermediate`: 16 (0.22%)

---

## 3. BioSample Metadata Retrieval Accounting

Successful retrievals were calculated strictly using the intersection between requested and returned accessions:

- **Requested BioSample Accessions**: 7,218
- **Returned BioSample Accessions**: 7,218
- **Matched Accessions (Requested ∩ Returned)**: 7,218 (**100.00%** retrieval success rate)
- **Missing Accessions (Requested - Returned)**: 0
- **Unexpected Accessions (Returned - Requested)**: 0
- **Duplicate BioSample Responses**: 0
- **Batch Configuration**: 49 batches of 150 accessions
- **Cache Key Integrity**: Deterministic SHA-256 hashes of sorted accession batches (`batch_<hash>.xml`).

### Recovered Attribute Coverage:

| Recovered Attribute | Field Name | Populated Records | Coverage (%) | Description |
|---|---|---|---|---|
| **Submitting Organization** | `submitting_organization` | 7,219 | **100.0%** | Center submitting genome/BioSample (Owner/Name) |
| **Specimen Collected By** | `collected_by` | 7,136 | **98.9%** | Health authority or clinical collection facility |
| **Organism Isolated By** | `isolated_by` | 0 | **0.0%** | Clinical microbiology laboratory isolating strain |
| **BioProject Accession** | `bioproject_accession` | 6,876 | **95.2%** | Associated NCBI BioProject ID (e.g. PRJNA...) |
| **SRA Accession** | `sra_accession` | 6,610 | **91.6%** | Sequence Read Archive experiment/sample ID |
| **Geographic Location** | `bs_geo_loc_name_raw` | 7,193 | **99.6%** | Raw geographic origin string |
| **Parsed Country** | `geo_parsed_country` | 7,192 | **99.6%** | Validated country of origin |
| **Parsed Subregion** | `geo_parsed_subregion` | 5,777 | **80.0%** | Validated state, province, or city |
| **Isolation Source** | `bs_isolation_source` | 7,200 | **99.7%** | Specimen type (blood, urine, rectal swab) |
| **Host Organism** | `bs_host` | 4,240 | **58.7%** | Host species (primarily *Homo sapiens*) |

---

## 4. Collection Date Concordance & Precision Analysis

> [!IMPORTANT]
> Agreement between NCBI AST `Collection date` and BioSample `collection_date` reflects **internal metadata consistency** between NCBI database records. It does **not** constitute independent clinical verification of the true patient specimen collection date.

```
+---------------------------------------------------------------------------------------+
| COLLECTION DATE CONCORDANCE BREAKDOWN                                                 |
+-----------------------------------+--------------------+------------------------------+
| Comparison Classification         | Count              | Percentage                   |
+-----------------------------------+--------------------+------------------------------+
| EXACT_AGREEMENT                   | 7,219              | 100.00%                     |
+-----------------------------------+--------------------+------------------------------+
```

### Date Precision Limitation:
While dates show high concordance, the temporal precision is severely fragmented:
- **Year Precision Only (`YYYY`)**: **3,883 records (53.79%)**.
- **Full Day Precision (`YYYY-MM-DD`)**: **3,051 records (42.26%)**.
- **Year-Month Precision (`YYYY-MM`)**: **285 records (3.95%)**.
- **Unsupported Ranges / Timestamps / Missing**: **0 records**.

> [!WARNING]
> 53.8% of records do not document the month of specimen collection. Monthly surveillance binning cannot be performed on these records without discarding more than half the dataset.

---

## 5. Laboratory Provenance Audit & Classification

Each record was classified according to strict scientific standards:
- **VERIFIED**: Requires explicit evidence that the institution performed the AST testing.
- **POSSIBLE_PROXY**: Sample collector, organism isolator, or sequencing submitter documented, but AST-testing role unverified.
- **UNKNOWN**: No identifiable institution documented.

```
+---------------------------------------------------------------------------------------+
| LABORATORY PROVENANCE CLASSIFICATION                                                  |
+--------------------+--------------------+---------------------------------------------+
| Tier               | Count              | Percentage & Definition                     |
+--------------------+--------------------+---------------------------------------------+
| POSSIBLE_PROXY     | 7,219              | 100.00%                                      |
+--------------------+--------------------+---------------------------------------------+
```

### Scientific Provenance Audit Findings:
1. **VERIFIED (0 records, 0.00%)**: Not a single record in the NCBI AST export contains explicit metadata confirming which clinical microbiology laboratory conducted the antimicrobial susceptibility testing.
2. **POSSIBLE_PROXY (7,219 records, 100.00%)**: Identified institutions are specimen collectors (`collected_by`), isolation entities (`isolated_by`), or genome sequencing submitters (`submitting_organization`), none of which are verified AST testing facilities.
3. **UNKNOWN (0 records, 0.00%)**: No institutional attribution available.

---

## 6. Geographic Quality Assessment

- **Populated Location Strings**: 7,193 / 7,219 (99.64%)
- **Successfully Parsed Country**: 7,192 / 7,219 (99.63%)
- **Successfully Parsed Subregion (State/Province)**: 5,777 / 7,219 (80.02%)

---

## 7. Limitations & Scientific Impact on Surveillance Engine

1. **Confounding in Submitting Hubs**: Major submitters like the `Broad Institute` sequence isolates collected from dozens of independent hospitals. Grouping isolates by submitting center would artificially cluster independent hospital epidemics into a single synthetic 'laboratory'.
2. **Temporal Sparsity**: With over half of isolates lacking month precision, constructing consecutive 12-month baseline calibration windows $(t \in [0, 11])$ is mathematically unfeasible without discarding over half the dataset.
3. **Conclusion for Real-World Validation**: While NCBI BioSample metadata significantly enriches geographic and institutional context, **it cannot serve as the primary dataset for laboratory-specific CUSUM change detection**. WHONET-standardized laboratory information system exports (which explicitly track `LAB_CODE` and daily specimen dates) remain the scientifically defensible path for Milestone 7 real-world evaluation.