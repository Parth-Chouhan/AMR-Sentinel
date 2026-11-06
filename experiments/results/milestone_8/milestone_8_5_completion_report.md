# AMR Sentinel — Milestone 8.5 Completion Report
## Research Gap Analysis, Contribution Validation, and Positioning

**Document:** `experiments/results/milestone_8/milestone_8_5_completion_report.md`  
**Milestone:** 8.5  
**Date:** November 2026  
**Status:** Completed & Validated  
**Preceding Checkpoints:**
- Milestone 8.3: Commit `ceb3ce8`
- Milestone 8.4 Verification & Commit: Commit `4f18205`
- Milestone 8.5 Checkpoint: (to be recorded upon commit)

---

## 1. Executive Summary & Work Completed

Milestone 8.5 completes the rigorous scientific gap analysis, contribution validation, and research positioning for the AMR Sentinel framework.

Building directly upon the ground-truth evidence audit (Milestone 8.1), scientific literature review and problem formulation (Milestone 8.2), experimental evidence synthesis and quantitative consistency audit (Milestone 8.3), and external AST data interpretation and limitation analysis (Milestone 8.4), this milestone systematically addresses five core objectives:

1. **Milestone 8.4 Independent Verification & Formal Checkpoint:**
   Verified that all four Milestone 8.4 deliverables (`external_evidence_interpretation.md`, `external_data_limitations_matrix.csv`, `future_laboratory_data_specification.md`, `external_evidence_claims_register.csv`) were complete, validated that unresolved methodological questions were integrated into `quantitative_consistency_audit.md`, confirmed that all 269 tests passed, and committed Milestone 8.4 to Git under commit hash `4f18205`.

2. **Prior-Art and Research Gap Analysis (`research_gap_analysis.md`):**
   Conducted an exhaustive evaluation of candidate research gaps (G1–G6) against established SPC literature (Shewhart 1931; Page 1954; Lucas 1982; Hawkins & Olwell 1998; Woodall 2006; Sonesson & Bock 2003; Fricker 2013) and nosocomial surveillance implementations (Morton et al. 2001; Righi et al. 2017; Stelling & O'Brien 1997; WHO GLASS 2020; ECDC EARS-Net 2022; ICMR AMRSN 2023). Differentiated genuine opportunities from established problems.

3. **Rigorous Contribution Validation (`contribution_validation_matrix.csv`):**
   Classified candidate project contributions into four formal tiers:
   - **Type A:** Established statistical methodology.
   - **Type B:** Engineering integration of existing methods.
   - **Type C:** Empirical evaluation contribution.
   - **Type D:** Potential methodological contribution requiring further validation.
   Explicitly bounded permitted claims and barred unsupported claims for each item.

4. **Defensible Research Positioning Statement (`research_positioning_statement.md`):**
   Formulated a defensible working research statement, central research question, four testable hypotheses with empirical verification statuses from Milestone 6 benchmarks, and explicit negative declarations (what the project must NOT claim).

5. **Exhaustive Documentation of Methodological Open Issues (`methodological_open_issues.md`):**
   Investigated and resolved four subtle statistical and aggregation questions:
   - Why aggregate overall sensitivity ($\bar{S}_{\text{overall}}$) differs from the macro-product of aggregate coverage and conditional sensitivity ($\bar{C} \times \bar{S}_{\text{cond}}$) due to cross-seed covariance and Jensen's inequality.
   - Why missed-shift rate is the complement of overall network sensitivity ($1 - S_{\text{overall}}$), not of conditional sensitivity ($1 - S_{\text{cond}}$).
   - Why the Rule of Three 95% upper bound of 0.042% relies on an i.i.d. assumption that is modified by Markovian serial correlation within CUSUM accumulators, alongside laboratory-level bounding (1.0%).
   - Clarified the empirical tuning versus theoretical derivation of $\text{ARL}_0 > 500$ months.
   - Assessed non-ignorable missingness (MNAR) and synthetic parametric assumptions.

---

## 2. Inventory of Milestone 8.5 Deliverables

| Deliverable Path | Description | Status |
| :--- | :--- | :---: |
| `experiments/results/milestone_8/research_gap_analysis.md` | Comprehensive prior-art comparison, candidate gap evaluation, and novelty boundaries | **Complete** |
| `experiments/results/milestone_8/contribution_validation_matrix.csv` | Structured classification of candidate contributions into Types A–D with permitted vs barred claims | **Complete** |
| `experiments/results/milestone_8/research_positioning_statement.md` | Central statement, testable hypotheses, defensible contributions, and explicit non-claims | **Complete** |
| `experiments/results/milestone_8/methodological_open_issues.md` | In-depth audit of quantitative aggregation subtleties, statistical assumptions, and open issues | **Complete** |
| `experiments/results/milestone_8/milestone_8_5_completion_report.md` | Synthesis of work completed, verified evidence, test status, and Git checkpoint | **Complete** |

---

## 3. Verified Evidence vs Unverified Citations

### 3.1 Authoritatively Verified Primary Artifacts
All quantitative claims, percentages, parameters, and tables in Milestone 8.5 are verified directly against frozen repository artifacts:
- Milestone 6 integrated run metadata: `experiments/results/milestone_6/integrated_run_metadata.json`
- Milestone 6 scenario summary: `experiments/results/milestone_6/scenario_summary.csv`
- Milestone 6 detection performance: `experiments/results/milestone_6/detection_performance.csv`
- Milestone 7.2 metadata recovery summary: `data/external/ncbi/processed/ncbi_retrieval_summary.json`
- Milestone 7.3 analysis summary: `experiments/results/milestone_7/milestone_7_3/milestone_7_3_analysis_summary.json`
- Milestone 8.3 quantitative consistency audit: `experiments/results/milestone_8/quantitative_consistency_audit.md`
- Milestone 8.4 external AST evidence interpretation: `experiments/results/milestone_8/external_evidence_interpretation.md`

### 3.2 Unverified Citations Transparently Flagged
In accordance with scientific integrity guidelines, literature citations that were referenced in legacy handover notes or informal draft sections but lack explicit BibTeX entries in `references.bib` or independent local verification have been explicitly flagged with **`[UNVERIFIED]`**:
1. *Moustakides, G. V. (1986)* — "Optimal stopping times for detecting changes in distributions" (*Annals of Statistics*). Foundational CUSUM optimality theorem; conceptually verified but not present in local `references.bib`.
2. *Jensen, W. A., et al. (2006)* — Review of Phase I estimation error effects on control charts. Conceptually valid; flagged as unverified in local bibliography.
3. *Killick, R. & Eckley, I. A. (2014)* and *Adams, R. P. & MacKay, D. J. C. (2007)* — Changepoint literature; cited for context on general segmentation methods; flagged as unverified in local bibliography.

---

## 4. Regression Test Suite Execution

Prior to sealing this milestone, the full automated test suite was executed across the repository:

- **Command:** `.venv\Scripts\python.exe -m pytest -q`
- **Result:** **269 passed in 35.48s**
- **Failures:** 0
- **Warnings:** 0

All regression tests spanning Milestone 1 (synthetic data generator), Milestone 2 (threshold detector), Milestone 3 (CUSUM detector), Milestone 4 (stress testing), Milestone 5 (baseline integrity and calibration), Milestone 6 (integrated evaluation), Milestone 7.2 (NCBI metadata recovery), and Milestone 7.3 (descriptive AST pipeline) continue to pass with 100% reproducibility.

---

## 5. Git Checkpoint Verification

- **Milestone 8.4 Commit:** `4f18205` ("Milestone 8.4: External AST evidence interpretation, limitations matrix, future data specification, claims register, and unresolved methodological questions")
- **Milestone 8.5 Staged Files:**
  - `experiments/results/milestone_8/research_gap_analysis.md`
  - `experiments/results/milestone_8/contribution_validation_matrix.csv`
  - `experiments/results/milestone_8/research_positioning_statement.md`
  - `experiments/results/milestone_8/methodological_open_issues.md`
  - `experiments/results/milestone_8/milestone_8_5_completion_report.md`
- **Working Tree:** To be committed cleanly upon completion of Phase 7.

---

## 6. Readiness for Milestone 8.6

Milestone 8.5 establishes the complete scientific, methodological, and evidentiary framework necessary to proceed to **Milestone 8.6: Manuscript Drafting / Final Research Synthesis**.

All claims have been audited, all boundaries established, and all quantitative figures reconciled with zero unresolved discrepancies.
