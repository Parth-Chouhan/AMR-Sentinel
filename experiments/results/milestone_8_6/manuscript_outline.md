# AMR Sentinel — Milestone 8.6
## Academic Manuscript Outline & Target Journal Strategy

**Document:** `experiments/results/milestone_8_6/manuscript_outline.md`  
**Milestone:** 8.6 — Research Synthesis & Manuscript Preparation  
**Date:** November 2026  
**Status:** Completed  
**Proposed Title:** *Evaluating Baseline-Integrity-Gated Sequential Surveillance for Antimicrobial Resistance in Heterogeneous Laboratory Networks: A Synthetic Benchmark and Data Feasibility Study*

---

## 1. Target Journals & Publication Strategy

### Primary Target: *Journal of the American Medical Informatics Association (JAMIA)*
- **Rationale:** JAMIA prioritizes rigorous biomedical informatics methodologies, clinical decision support, surveillance system architecture, and evaluation under data quality constraints. The formal decoupling of baseline qualification from sequential detection, combined with coverage-aware evaluation, directly aligns with JAMIA's scope.
- **Article Type:** Research Application / Methodology (target: 4,000–5,000 words, up to 6 display items).

### Alternative Target A: *PLOS Computational Biology*
- **Rationale:** Focuses on computational models of disease, biological data science, and quantitative methodology. Strong match for the statistical process control and changepoint benchmarking framework.
- **Article Type:** Research Article (no strict word limit, typically 5,000–6,500 words).

### Alternative Target B: *Lancet Digital Health* or *Journal of Hospital Infection*
- **Rationale:** Focuses on clinical microbiology informatics, healthcare-associated infection monitoring, and health systems data quality. Emphasizes the public health consequences of unexamined baseline contamination and false-alarm alert fatigue.

---

## 2. Structural Outline and Section Breakdown

### Front Matter
- **Title:** *Evaluating Baseline-Integrity-Gated Sequential Surveillance for Antimicrobial Resistance in Heterogeneous Laboratory Networks: A Synthetic Benchmark and Data Feasibility Study*
- **Short Running Title:** *Baseline-Gated Sequential AMR Surveillance*
- **Abstract (Structured, ~300 words):**
  - **Objective:** Address false alarms and signal masking in multi-facility AMR surveillance.
  - **Methods:** Formulate facility-specific binomial CUSUM coupled with automated Phase I baseline screening (volume, Davies-corrected changepoint, logistic trend) yielding a three-state gate (`ACCEPTED`, `REVIEW`, `REJECTED`). Evaluate across a 15-scenario synthetic benchmark (33,000 series, 450 paired runs) and audit 7,219 external NCBI AST records.
  - **Results:** Fixed thresholding produced 34.62% false alerts under heterogeneity. CUSUM maintained 0.00% false alarms. Gated CUSUM intercepted 100% of contaminated baselines, achieving 95.87% conditional sensitivity on accepted baselines and 80.38% overall network sensitivity at 79.20% coverage. External NCBI records contained 0.00% verified testing-laboratory provenance.
  - **Conclusion:** Automated Phase I integrity screening prevents signal masking, but requires reporting monitoring coverage alongside sensitivity to represent network protection accurately.
- **Keywords:** Antimicrobial Resistance, Statistical Process Control, Cumulative Sum (CUSUM), Biosurveillance, Data Quality, Changepoint Detection, Surveillance Coverage.

---

### Section-by-Section Plan

| Section Number | Section Title | Target Word Count | Key Topics / Content | Display Items Mapped |
| :---: | :--- | :---: | :--- | :---: |
| **1** | Title, Abstract, Keywords | 350 | Formal metadata, structured abstract, 6 MeSH keywords | — |
| **2** | Introduction | 600 | Global AMR crisis; operational latency of WHO GLASS / EARS-Net; need for facility-level early warning; alert fatigue vs signal masking | — |
| **3** | Background and Related Work | 800 | Shewhart charts (Morton 2001); CUSUM in hospital epidemiology (Righi 2017); Woodall (2006) Phase I/Phase II taxonomy; WHONET and SaTScan | Table 1 (Prior Art Matrix) |
| **4** | Research Problem and Objectives | 500 | Five core failure modes; inter-lab baseline heterogeneity; unexamined baseline contamination; variable monthly volumes; coverage distortion | — |
| **5** | Methodology Overview | 450 | End-to-end framework architecture; decoupling Phase I gating from Phase II sequential monitoring; four strategy definitions (A–D) | Figure 1 (Architecture Diagram) |
| **6** | Synthetic Experimental Design | 600 | Data generation engine (NegBinomial volume, Beta baselines); seed isolation (calibration vs evaluation); 15 stress scenarios | Table 2 (15 Scenario Specifications) |
| **7** | Baseline Integrity Assessment | 650 | Phase I estimation; volume sufficiency; Davies-corrected profile GLR changepoint test; logistic trend test; 3-state decision rules | Figure 2 (Integrity Gate Workflow) |
| **8** | Sequential Detection Strategies | 500 | Strategy A (Fixed Threshold); Strategy B (Unscreened CUSUM); Strategy C (Integrity-Gated CUSUM); Strategy D (Review-Override CUSUM) | — |
| **9** | Evaluation Metrics and Denominators | 550 | Mathematical definitions: $C$, $S_{\text{cond}}$, $S_{\text{overall}}$, $\text{FAR}_{\text{obs}}$, $\text{FAE}$, detection delay; micro vs macro averaging; missed-shift decomposition | — |
| **10** | Experimental Results | 1,200 | Benchmark findings across stable, shift, contamination, missingness, and volume stress scenarios; paired comparisons | Table 3, Table 4, Figures 3–5 |
| **11** | External AST Descriptive Analysis | 750 | 7,219 NCBI meropenem AST records; 1.17% resistance; CLSI (0.64%) vs EUCAST (5.44%) selective reporting; 0.00% verified lab provenance | Table 5, Figure 6 |
| **12** | Discussion | 850 | Synthesis of findings; the coverage–sensitivity trade-off; operational implications for hospital networks; comparison to existing systems | — |
| **13** | Limitations | 500 | Synthetic benchmark reliance; non-ignorable missingness (MNAR); lack of clinical deployment; public AST data limitations | — |
| **14** | Threats to Validity | 400 | Internal validity (seed pairing, parameter clamping); external validity (distributional assumptions); construct validity (metric definitions) | — |
| **15** | Conclusion | 300 | Summary of conclusions; core recommendation: adopt coverage-stratified surveillance evaluation | — |
| **16** | Declarations & Reproducibility | 250 | Open-source code availability, data availability, computational environment | — |
| **17** | References | — | Fully verified bibliography from `references.bib` | — |

---

## 3. Strict Scientific Boundaries & Authoritative Guidance

The manuscript draft must enforce the following non-negotiable boundaries:
1. **No Novelty Overstatement:** The CUSUM detector is explicitly attributed to Page (1954), counted CUSUM to Lucas (1982), and Phase I/II taxonomy to Woodall (2006). Novelty is claimed strictly for the empirical benchmarking of the decoupled 3-state gate and coverage-aware reporting standards.
2. **Synthetic Boundary:** All detection performance claims ($S_{\text{cond}}$, $\text{FAR}$, delay) must be explicitly identified as derived from controlled synthetic benchmarks.
3. **External Data Boundary:** The 7,219 NCBI records must be described strictly as an observational descriptive dataset and feasibility audit. Under no circumstances may the NCBI data be claimed to validate the CUSUM detector.
4. **No Unqualified $\text{ARL}_0$ Claims:** Prohibit citing $\text{ARL}_0 > 500$ months without stating that it is an extrapolated design expectation rather than an exact analytical derivation.
5. **No Independent Rule of Three Claims:** Prohibit asserting an unqualified $0.042\%$ bound without stating the i.i.d. assumption and reporting the stream-level $1.0\%$ bound.
