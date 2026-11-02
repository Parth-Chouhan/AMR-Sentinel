# Milestone 7 Dataset Feasibility & Discovery Report: Real-World AMR Surveillance Data

**Project:** AMR Sentinel — Uncertainty-Calibrated Antimicrobial Resistance Surveillance  
**Document:** `experiments/results/milestone_7/dataset_feasibility_report.md`  
**Date:** 2026-10-30  
**Status:** Feasibility Discovery (No external data downloaded, fabricated, or processed)  
**Notice:** *This report evaluates external real-world antimicrobial resistance (AMR) surveillance data sources for potential integration into the AMR Sentinel research evaluation pipeline.*

---

## 1. Executive Summary & Objective

In Milestones 1–6, AMR Sentinel established and audited an end-to-end change-detection pipeline using synthetic simulation models. 

**Milestone 7 Objective**: Identify, audit, and design schema ingestion pathways for credible, publicly accessible, or research-requestable real-world AMR surveillance datasets. The key technical requirement is evaluating whether candidate datasets can support **laboratory-month longitudinal change-detection**:
$$\text{Observation: } (\text{lab\_id}, \text{month}, n_{\text{tested}}, n_{\text{resistant}})$$

This report evaluates seven major surveillance systems across national, regional, and global bodies.

---

## 2. In-Depth Audit of Candidate Surveillance Data Sources

### Source 1: WHO GLASS (Global Antimicrobial Resistance and Use Surveillance System)
- **Governance**: World Health Organization (WHO), Division of Antimicrobial Resistance.
- **Public Accessibility**: **Publicly accessible with caveats**. National-level aggregated summaries are openly downloadable from the WHO Global Health Observatory (GHO) and GLASS interactive data visualization dashboards.
- **Download / Request Mechanism**: Direct download via the WHO GHO portal (CSV/JSON). Member state national focal points submit structured files via the GLASS IT platform. Individual laboratory-level line lists are submitted by participating national reference centers under member-state data-sharing agreements and are **not** openly downloadable in raw laboratory-identifiable form for privacy and governance reasons.
- **Data Architecture & Formats**:
  - **Aggregated RIS Format**: Standard comma-delimited `.csv` containing counts of Resistant (R), Intermediate (I), and Susceptible (S) isolates stratified by pathogen, antimicrobial agent, specimen type (blood, urine, stool, genital), patient origin (community vs. hospital-acquired), age group, and gender.
  - **Aggregated SAMPLE Format**: Provides specimen denominator statistics (total patients from whom diagnostic specimens were collected).
  - **Individual-Level Format**: De-identified specimen line-lists (patient encryption token, collection date, pathogen, antimicrobial susceptibility test [AST] results).
- **Available Fields**:
  - Organism: Standardized WHO/GLASS pathogen codes (*E. coli*, *K. pneumoniae*, *Acinetobacter* spp., *S. aureus*, *S. pneumoniae*, *Salmonella* spp., *Shigella* spp., *Neisseria gonorrhoeae*).
  - Antibiotic: Standardized ATC/GLASS antimicrobial codes (e.g. AMP, CIP, CRO, MEM, VAN, COL).
  - Specimen: Blood, Urine, Stool, Urethral/Cervical swabs.
  - Laboratory / Site: Country-level code in public files; surveillance site ID (`SITE_ID`) in national submission files.
  - Date: Year of reporting in public GHO downloads; monthly/specimen date in national raw submissions.
- **Granularity**: **Public GHO data is Country-Year aggregated**. Raw national submissions are Site-Month or Patient-Isolate.
- **Missingness & Limitations**: High variation in diagnostic stewardship between participating nations; blood culture contamination rates vary; susceptibility testing methodologies (CLSI vs. EUCAST) require harmonization.
- **Licensing**: Creative Commons Attribution-NonCommercial-ShareAlike 3.0 IGO (CC BY-NC-SA 3.0 IGO).
- **Feasibility for Laboratory-Month Surveillance**:
  - **Public GHO Downloads**: **Low** (temporal resolution is yearly; spatial resolution is country-level).
  - **GLASS National Reporting Microdata / National Submissions**: **High** if accessing participating institutional extracts with `SITE_ID` and specimen dates.

---

### Source 2: WHONET-Compatible Surveillance Datasets & Public Repositories
- **Governance**: WHO Collaborating Centre for Surveillance of Antimicrobial Resistance (Brigham and Women’s Hospital, Boston, USA).
- **Public Accessibility**: **Freely and openly accessible**. WHONET is the global standard laboratory information software used in $>130$ countries and $>2,500$ laboratories. Standard demonstration, benchmark, and open research datasets are distributed with the software and via academic/public health open repositories (e.g., Zenodo, Dryad, GitHub, PhysioNet).
- **Download / Request Mechanism**: Direct open download (`.sqlite`, `.csv`, `.txt`, `.dta`, or native WHONET `.ris`/`.sample` formats).
- **Data Architecture & Formats**:
  - Native WHONET SQLite database or ASCII delimited flat tables.
  - Structure: **De-identified patient-isolate line-lists**. Each row represents a single positive culture isolate.
- **Available Fields**:
  - `Identification`: `LAB_CODE` (unique laboratory/hospital identifier), `PATIENT_ID` (anonymized/hashed), `SPEC_NUM` (specimen accession number).
  - `Temporal`: `SPEC_DATE` (specimen collection date: DD/MM/YYYY), `ADMIS_DATE` (admission date).
  - `Clinical`: `SPEC_TYPE` (blood, urine, sputum, CSF, wound), `DEPARTMENT` (ICU, outpatient, surgical ward), `ORIGIN` (community vs. hospital acquired).
  - `Microbiological`: `ORGANISM` (three-letter WHONET organism code, e.g. `eco` = *E. coli*, `kpn` = *K. pneumoniae*, `sau` = *S. aureus*).
  - `Antimicrobial Susceptibility`: Quantitative disk diffusion zone diameters (mm), quantitative Minimum Inhibitory Concentrations (MIC, $\mu\text{g/mL}$), and categorical interpretive classifications (`R`, `I`, `S`) for panels of 20–40 antibiotics per isolate according to CLSI or EUCAST breakpoints.
- **Granularity**: **Individual patient-isolate level**. Aggregatable to exact laboratory-month counts.
- **Missingness & Limitations**: Incomplete antibiotic panels (not all isolates tested against all reserve drugs; cascade testing); variable date completeness; deduplication of repeat cultures required.
- **Licensing**: Open Access / Public Domain / MIT or CC-BY depending on the hosting repository.
- **Feasibility for Laboratory-Month Surveillance**: **VERY HIGH (OPTIMAL)**. Directly supports monthly aggregation by laboratory, pathogen, and antibiotic with full denominator tracking.

---

### Source 3: ICMR AMRSN (Antimicrobial Resistance Research and Surveillance Network, India)
- **Governance**: Indian Council of Medical Research (ICMR), Government of India.
- **Public Accessibility**: **Partially accessible (Aggregated Reports open; raw microdata upon formal data request)**.
  - Annual surveillance reports are published openly in PDF format on the official ICMR portal (`icmr.gov.in/reports.html` and `iamrsn.icmr.org.in`).
  - Structured research datasets are cataloged on the ICMR Data Repository (`datacentre.icmr.org.in`).
- **Download / Request Mechanism**:
  - Annual Reports: Direct PDF download covering 30+ regional tertiary medical centers across India.
  - Raw Datasets: Formal research data request submission through the ICMR Data Repository portal with institutional ethics approval.
- **Available Fields in Published Surveillance Data**:
  - Organisms: Priority pathogens (*E. coli*, *K. pneumoniae*, *A. baumannii*, *P. aeruginosa*, *S. aureus*, *Enterococcus* spp., *Salmonella enterica*).
  - Antibiotics: Carbapenems (imipenem, meropenem), colistin, fluoroquinolones, cephalosporins, tigecycline, linezolid, vancomycin.
  - Susceptibility: Percentage resistance (%R) and isolate counts ($N$).
  - Laboratories: Participating tertiary centers (e.g. AIIMS New Delhi, CMC Vellore, JIPMER, PGIMER Chandigarh).
  - Specimen: Bloodstream infections (BSI), urinary tract infections (UTI), respiratory, deep pus.
  - Date: Calendar year summaries (e.g. 2017 to 2023 reports).
- **Granularity**: Published annual reports are Center-Year aggregated. Microdata (managed via WHONET at nodal centers) is patient-isolate level.
- **Missingness & Limitations**: Publicly available data is currently locked in formatted PDF tables, requiring programmatic OCR/table extraction; temporal resolution in reports is annual rather than monthly.
- **Licensing**: Government of India Open Data / Academic research citation.
- **Feasibility for Laboratory-Month Surveillance**:
  - **Annual PDF reports**: **Low** for monthly sequential change detection (annual resolution only).
  - **Formal ICMR Data Centre Request**: **High** if longitudinal monthly extract is approved.

---

### Source 4: NCDC India (National Centre for Disease Control — NARS-Net)
- **Governance**: National Centre for Disease Control (NCDC), Ministry of Health and Family Welfare (MoHFW), Government of India.
- **Public Accessibility**: **Partially accessible (Annual Reports and Semi-Annual Bulletins open; network microdata restricted)**.
- **Download / Request Mechanism**:
  - Published reports, bulletins, and standard operating procedures (SOPs) are downloadable from `ncdc.mohfw.gov.in`.
  - Raw surveillance database is maintained within NARS-Net using WHONET; external research access requires institutional approval from MoHFW.
- **Available Fields**:
  - Organisms: WHO/National priority pathogens.
  - Specimens: Blood, urine, respiratory, sterile body fluids.
  - AST: Breakpoint interpretations according to CLSI guidelines.
  - Laboratories: 35+ state medical colleges and surveillance network sites.
  - Date: Half-yearly and annual surveillance periods.
- **Granularity**: Published reports provide network-wide and site-specific annual/semi-annual aggregations.
- **Missingness & Limitations**: Temporal reporting is semi-annual or annual in public documents.
- **Licensing**: Official Government Publication; free for non-commercial public health analysis.
- **Feasibility for Laboratory-Month Surveillance**: **Moderate**. High credibility and national relevance, but requires formal data agreements for monthly temporal resolution.

---

### Source 5: ECDC EARS-Net (European Antimicrobial Resistance Surveillance Network)
- **Governance**: European Centre for Disease Prevention and Control (ECDC).
- **Public Accessibility**: **Fully open and freely downloadable**.
- **Download / Request Mechanism**: Direct download via the interactive [ECDC Surveillance Atlas of Infectious Diseases](https://atlas.ecdc.europa.eu/) into `.csv` or `.xlsx` files without registration.
- **Data Architecture & Formats**:
  - Tabular `.csv` exports containing national and regional isolate counts.
  - Individual isolate microdata available to researchers through ECDC Data Request applications.
- **Available Fields**:
  - Pathogens: *E. coli*, *K. pneumoniae*, *P. aeruginosa*, *Acinetobacter* spp., *S. aureus*, *S. pneumoniae*, *E. faecalis*, *E. faecium*.
  - Specimen: Invasive isolates only (Blood and Cerebrospinal Fluid).
  - Antibiotics: Key therapeutic classes (beta-lactams, fluoroquinolones, aminoglycosides, carbapenems, glycopeptides).
  - Geographic: 30 EU/EEA countries with reporting laboratory coverage percentages.
  - Temporal: Year and quarter in public portal; collection date in microdata.
- **Granularity**: Country-year and country-quarter in public portal; isolate line-list in microdata.
- **Licensing**: Open Access, free reuse with attribution to ECDC.
- **Feasibility for Laboratory-Month Surveillance**: **HIGH** (especially quarterly trends, or monthly if microdata is downloaded).

---

### Source 6: ResistanceMap (One Health Trust / Formerly CDDEP)
- **Governance**: One Health Trust (OHT), Washington DC / Bengaluru, India.
- **Public Accessibility**: **Open interactive query with tabular CSV export**.
- **Download / Request Mechanism**: Interactive queries at `resistancemap.onehealthtrust.org` allow direct export of filtered datasets to CSV. Bulk institutional database access is available for academic partnerships.
- **Data Architecture & Formats**: Structured tabular CSV files containing aggregated resistance proportions, resistant counts, and tested counts.
- **Available Fields**:
  - Pathogens: Major bacterial species.
  - Antibiotic Classes: Penicillins, 3rd/4th gen cephalosporins, carbapenems, fluoroquinolones, polymyxins.
  - Spatial: Global (over 60 countries, including high-density tracking for India, US, and Europe).
  - Temporal: Annual reporting series from 2000 to present.
- **Granularity**: National and state/province level.
- **Licensing**: Free for academic and research use with standard citation.
- **Feasibility for Laboratory-Month Surveillance**: **Moderate** (excellent longitudinal validation of multi-year resistance trajectories, but public portal aggregates at the annual level).

---

### Source 7: NCBI Pathogen Detection & BioProject AMR Isolates
- **Governance**: National Center for Biotechnology Information (NCBI / NIH), USA.
- **Public Accessibility**: **100% open access, direct bulk download via FTP/HTTP API**.
- **Download / Request Mechanism**: Direct download from `ftp.ncbi.nlm.nih.gov/pathogen/` or NCBI Pathogen Detection web portal without registration.
- **Data Architecture & Formats**: TSV / CSV / JSON metadata paired with genomic assemblies. Contains over 1.5 million bacterial isolates with comprehensive AST metadata.
- **Available Fields**:
  - `isolate_id`, `biosample_id`, `submitting_organization` (often laboratory or sequencing center).
  - `collection_date` (exact date YYYY-MM-DD or year-month YYYY-MM).
  - `scientific_name` (exact bacterial species).
  - `antimicrobial_susceptibility_testing` table: drug name, tested method (broth microdilution, disk diffusion), measurement value (MIC in $\mu\text{g/mL}$ or zone diameter in mm), and clinical interpretation (`resistant`, `susceptible`, `intermediate`).
- **Granularity**: **Individual isolate line-list with exact collection dates and submitting laboratory metadata**.
- **Missingness & Limitations**: AST metadata completeness varies (some isolates have whole-genome sequencing but no phenotype AST records; others have complete panels).
- **Licensing**: Public Domain (NIH / US Government).
- **Feasibility for Laboratory-Month Surveillance**: **VERY HIGH**. Enables exact laboratory-month aggregation of resistant and tested counts across multi-year surveillance histories.

---

## 3. Comparative Dataset Feasibility Matrix

```
+-------------------------------------------------------------------------------------------------------------------------------+
| REAL-WORLD AMR DATASET FEASIBILITY EVALUATION MATRIX                                                                          |
+---------------------+-------------------+---------------------+--------------------+--------------------+---------------------+
| Source              | Public Access     | Native Resolution   | Laboratory ID?     | Date/Month Field?  | Feasibility for AGY |
+---------------------+-------------------+---------------------+--------------------+--------------------+---------------------+
| 1. WHO GLASS        | Open (GHO portal) | Country-Year        | No (public GHO)    | Year only (public) | MODERATE (Macro)    |
| 2. WHONET Benchmark | Open (Direct CSV) | Patient-Isolate     | YES (Lab Code)     | YES (DD/MM/YYYY)   | EXCELLENT (Optimal) |
| 3. ICMR AMRSN       | Partial (PDF open)| Center-Year (PDF)   | YES (Tertiary Ctr) | Annual (public PDF)| MODERATE-HIGH (Rpt) |
| 4. NCDC NARS-Net    | Partial (PDF/Web) | Network-Year        | Partial (Sites)    | Semi-annual/Annual | MODERATE            |
| 5. ECDC EARS-Net    | Open (Atlas CSV)  | Country-Quarter     | Restricted         | Quarter / Date     | HIGH (Quarterly)    |
| 6. ResistanceMap    | Open (Web CSV)    | Country-Year        | No                 | Year               | MODERATE (Macro)    |
| 7. NCBI Pathogen    | Open (FTP / TSV)  | Patient-Isolate     | YES (Submitter)    | YES (Exact Date)   | EXCELLENT (Micro)   |
+---------------------+-------------------+---------------------+--------------------+--------------------+---------------------+
```

---

## 4. Part 4: Data Compatibility & Schema Ingestion Architecture

To integrate real-world AMR data without modifying existing AMR Sentinel detectors (`CUSUMDetector`, `FixedThresholdDetector`), baseline estimators, or evaluation components, an ingestion adapter must transform patient-level or aggregated AST records into the canonical observation format:

```
Canonical AMR Sentinel Schema:
+-------------------+-----------+-----------------------------------------------------------------+
| Column Name       | Type      | Definition                                                      |
+-------------------+-----------+-----------------------------------------------------------------+
| lab_id            | str       | Unique facility identifier (e.g. 'LAB_01', 'HOSP_A')            |
| month             | int       | 0-indexed sequential month integer (0, 1, 2, ..., T-1)          |
| n_tested          | int       | Total unique patient isolates tested in that laboratory-month   |
| n_resistant       | int       | Total isolates interpreted as Resistant (R)                     |
+-------------------+-----------+-----------------------------------------------------------------+
```

### Proposed Pipeline Ingestion Architecture:

```
[Raw Real-World Data]
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 1. Specimen & Patient Deduplication (CLSI M39-A4 Guideline)                │
│    - Retain only the first isolate per patient per 30-day window            │
│    - Eliminate repeat surveillance swabs and screening duplicates           │
└─────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 2. Bug-Drug Stratification                                                 │
│    - Filter for target priority pathogen (e.g., Klebsiella pneumoniae)      │
│    - Filter for target antibiotic index class (e.g., Meropenem / Imipenem)  │
│    - Filter for invasive diagnostic specimen (e.g., Blood / CSF)            │
└─────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 3. Temporal Indexing                                                        │
│    - Map collection_date -> YYYY-MM                                         │
│    - Convert calendar months to 0-indexed sequential integers:              │
│      month_idx = (year - start_year) * 12 + (month - start_month)           │
└─────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 4. Monthly Aggregation per Laboratory                                       │
│    n_tested    = count(isolate_id where AST result in {'R', 'I', 'S'})      │
│    n_resistant = count(isolate_id where AST result == 'R')                  │
│    observed_prop = n_resistant / n_tested                                  │
└─────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
[Standard AMR Sentinel Input DataFrame]
       │
       ├─► BaselineIntegrityEngine.evaluate_all(df)
       ├─► FixedThresholdDetector.detect(df)
       └─► CUSUMDetector.detect(df, external_baselines=baselines)
```

### Clinical Deduplication Standards (CLSI M39-A4):
In routine hospital microbiology, repeat isolates from the same patient (e.g., daily blood cultures from a septic patient in an ICU) severely inflate resistant isolate counts. The adapter will implement the standard **CLSI M39-A4 protocol**:
- Filter records to include only **the first diagnostic isolate per patient per species within a 30-day surveillance episode**, regardless of specimen source.
- Categorize Intermediate (`I`) isolates according to user-selected EUCAST/CLSI harmonized definitions (either strictly resistant or separate category; default non-susceptible).

---

## 5. Milestone 7 Implementation Roadmap & Recommendations

1. **Recommended Primary Real-World Source**:
   - **WHONET Standardized Benchmark Isolate Datasets** and **NCBI Pathogen Detection Clinical AST Extracts**.
   - **Rationale**: Both provide de-identified patient-isolate records with exact specimen dates, facility identifiers, and full quantitative/qualitative AST panels without violating patient privacy or requiring restricted multi-month institutional review board clearances.
2. **Recommended Secondary Source**:
   - **ECDC EARS-Net Quarterly Invasive Isolates** and **ICMR Surveillance Extract**.
   - **Rationale**: Provides authoritative national reference benchmarks for secondary multi-country validation.
3. **No Code Modifications**:
   - The proposed ingestion adapter will sit strictly in an isolated preprocessing module (e.g. `src/data_adapters.py`), feeding the existing `IntegratedSurveillancePipeline` without modifying any detector or evaluator logic.

---

## 6. Audit Verdict: **FEASIBILITY CONFIRMED**

Real-world AMR datasets meeting all mathematical and temporal requirements of AMR Sentinel are documented, accessible, and ready for ingestion mapping in Milestone 7.

