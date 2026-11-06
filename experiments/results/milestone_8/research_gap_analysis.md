# AMR Sentinel — Milestone 8.5
## Research Gap Analysis: Prior Art, Candidate Gaps, and Novelty Assessment

**Document:** `experiments/results/milestone_8/research_gap_analysis.md`  
**Milestone:** 8.5  
**Date:** November 2026  
**Status:** Completed  
**Purpose:** Independently evaluate each candidate research gap against published literature, identify genuine methodological opportunities, and distinguish engineering integration from methodological contribution.

> [!IMPORTANT]
> All bibliographic references cited in this document are drawn from verified sources in `references.bib`. Unverified references are explicitly marked **[UNVERIFIED]**. No citations have been invented.

---

## 1. Prior-Art Landscape

### 1.1 Fixed-Threshold AMR Surveillance

**What is established:**
Fixed (absolute) threshold alerting in infection control is long-standing practice. WHONET (Stelling & O'Brien, 1997) supports threshold-based alerts. National surveillance programs including EARS-Net and GLASS use static aggregated reference rates. Morton et al. (2001) demonstrated Shewhart p-charts and c-charts for MRSA, noting their simplicity and clinical staff accessibility.

**Mathematical limitation (established in literature):**
Benneyan (1998) explicitly documented that proportion control charts (p-charts) with fixed 3σ control limits suffer severe instability when monthly denominators fluctuate. Woodall (2006) reviewed the general failure modes of Shewhart charts under heterogeneous baselines and low counts. The case against universal fixed thresholds in multi-facility networks is therefore a **well-documented limitation in the SPC literature**, not a novel discovery by AMR Sentinel.

**What AMR Sentinel adds:**
Empirical confirmation (Milestone 6, 15 scenarios, 30 seeds) of the specific magnitude of failure — including 34.62% observation-level FAR under heterogeneous baselines (Scenario 12) and 100% permanent alarm saturation when baseline > threshold (Scenario 2 with high-baseline configurations). These are **empirical quantifications of known problems**, not new theoretical contributions.

**Verdict:** Gap G1 (fixed thresholds on heterogeneous baselines) is **established in the literature**. AMR Sentinel provides empirical quantification. This is an **empirical evaluation contribution (Type C)**.

---

### 1.2 Sequential Detectors and Binomial CUSUM

**What is established:**
Page (1954) introduced CUSUM. The counted-data CUSUM for Poisson and binomial processes was developed by Lucas (1982) and comprehensively treated by Hawkins & Olwell (1998). Moustakides (1986) **[UNVERIFIED — cited in Milestone 8.2 but not in references.bib; not independently verified in this session]** proved CUSUM optimality under Lorden's criterion. The application of CUSUM to hospital infection surveillance was demonstrated by Righi et al. (2017). Sellick et al. (2003) applied Shewhart and CUSUM charts to infection control. Sonesson & Bock (2003) reviewed prospective statistical surveillance methods in public health.

**What AMR Sentinel adds:**
Application of binomial CUSUM with log-likelihood increments to monthly laboratory-level resistance proportions, with explicit handling of missing monthly observations (Z=0 on missing months), empirical pooled baseline estimation, and numerical clamping to prevent log(0).

**Verdict:** Gap is **fully addressed by existing literature**. The binomial CUSUM implementation is **engineering integration (Type B)**. Its application to resistance proportions (as opposed to infection counts) is a contextual adaptation, not a new mathematical method.

---

### 1.3 Phase I Baseline Contamination and Estimation Error

**What is established:**
Woodall (2006) is the foundational reference for Phase I vs Phase II taxonomy in healthcare surveillance. Woodall explicitly stated that "virtually all theoretical properties of Phase II monitoring strictly depend on the assumption that the Phase I process was in-control." Jensen et al. (2006) **[UNVERIFIED — cited in M8.2 prose but not in references.bib]** studied the effect of Phase I parameter estimation error on Phase II control chart properties. The general theoretical problem of contaminated Phase I data inflating p̂₀ and causing signal masking is **well-understood in the statistical process control literature**.

**What is less documented:**
Automated, computational screening of Phase I calibration data before surveillance initialization — specifically the combination of:
1. Volume and continuity sufficiency screening
2. Likelihood-ratio changepoint detection (Davies, 1987)
3. Logistic trend screening

implemented as a **unified three-state gate** (ACCEPTED/REVIEW/REJECTED) in a facility-level resistance surveillance pipeline — has limited direct precedent in published hospital surveillance literature. Righi et al. (2017) acknowledged the baseline contamination problem but applied only manual expert review without automated gating.

**Key distinction:**
The *theoretical* problem (Phase I estimation error) is fully established. The *automated three-state eligibility gating architecture* as an operational component of a resistance surveillance pipeline — with explicit monitoring coverage accounting — is not directly replicated in the reviewed literature.

**Verdict:** Gap G2 (sequential detectors undermined by contaminated calibration) is **theoretically established**. The automated three-state gate is a **potential methodological contribution (Type D)** requiring further validation, particularly because:
- The novelty depends on what unpublished clinical surveillance systems already implement
- The combinatorial screening approach is an engineering design choice within established statistical tests

---

### 1.4 Phase I Baseline Screening — Existing Approaches

**What exists:**
Davies (1987) provides the supremum distribution for likelihood-ratio changepoint tests when the changepoint location is a nuisance parameter — the mathematical basis of the changepoint screen used in AMR Sentinel.

The general class of retrospective changepoint detection methods (including binary segmentation, PELT, Bayesian changepoint) is well-developed in the literature (Killick & Eckley, 2014 **[UNVERIFIED]**; Adams & MacKay, 2007 **[UNVERIFIED]**).

What AMR Sentinel specifically implements — a profile GLR test with the Davies correction for nuisance parameters — is an established statistical procedure, not a novel method.

**Verdict:** The changepoint screening method is **established statistical methodology (Type A)**. Its integration into a surveillance pipeline is **engineering (Type B)**.

---

### 1.5 Baseline Eligibility Decoupled From Detection (Phase I / Phase II Separation)

**What is established:**
Woodall (2006) explicitly establishes Phase I and Phase II as distinct conceptual stages. The concept that Phase I must be completed before Phase II begins is foundational SPC doctrine.

**What is not directly established in reviewed literature:**
A formal three-state output gate (ACCEPTED / REVIEW / REJECTED) with explicit monitoring coverage reporting as a co-primary surveillance metric, applied to multi-facility resistance surveillance networks.

The critical distinction: Woodall's Phase I / Phase II taxonomy is a conceptual and theoretical framework. Implementing it as an automated computational eligibility gate with discrete decision outputs that directly affect the operational monitoring coverage fraction — and reporting this coverage as a co-equal metric alongside sensitivity — is an operational architecture pattern that has not been directly documented in the reviewed clinical surveillance literature.

**However:** The absence of published implementations does not establish novelty. Many clinical surveillance systems (commercial LIS, infection control software) may implement equivalent functionality without publishing the architecture. Claiming this as a novel contribution requires evidence that comparable systems do not exist — evidence which AMR Sentinel has not gathered.

**Verdict:** The architectural pattern has **limited direct precedent** in peer-reviewed literature as applied to AMR surveillance. It is best classified as a **potential methodological contribution (Type D)** with the caveat that novelty is unverified beyond the reviewed literature.

---

### 1.6 Coverage-Aware Sensitivity Reporting

**What is established:**
The mathematical relationship $S_{\text{overall}} = C \cdot S_{\text{cond}}$ is elementary conditional probability. No publication is needed to establish this identity.

**What is established in surveillance evaluation:**
Sensitivity and specificity reporting in surveillance evaluation is standard practice (Sonesson & Bock, 2003; Fricker, 2013). Coverage as a concept (what fraction of the population or network is monitored) is well-understood in public health surveillance.

**What is less explicitly documented:**
The formal adoption of monitoring coverage fraction $C$ as a **co-primary declared metric** alongside conditional sensitivity, in the specific context of baseline-gated facility-level resistance surveillance, with explicit documentation that sensitivity without coverage creates a misleading picture of network-level protection.

This is a matter of documentation and reporting practice more than statistical innovation. The mathematical content is not novel.

**Verdict:** This is primarily an **empirical evaluation contribution (Type C)** — establishing a documentation standard for how coverage-stratified sensitivity should be reported in gated surveillance evaluation. It is not a mathematical contribution.

---

### 1.7 Missing Data and Sample Volume Variability

**What is established:**
The impact of variable sample denominators on p-charts is documented in Benneyan (1998). The handling of missing observations in sequential surveillance (setting Z=0 for missing months) is an established convention. The binomial CUSUM naturally conditions on observed sample size n_t at each step, which addresses denominator variability without special handling.

**What AMR Sentinel adds:**
Explicit scenario-based empirical evaluation of random missing (25% MCAR), systematic missing (3-month blocks), and resistance-correlated missing (MNAR) under a binomial CUSUM architecture. The MNAR scenario (Scenario 11) is particularly interesting because correlated missingness can mask resistance signals (isolates are not tested during high-resistance periods, but the CUSUM does not accumulate negative evidence for missing observations).

**Verdict:** Variable volume handling is **established (Type A/B)**. Empirical evaluation across three distinct missingness patterns is an **empirical evaluation contribution (Type C)**.

---

### 1.8 Surveillance Systems: WHONET, GLASS, EARS-Net

**What is established:**
These systems are well-documented in the literature (Stelling & O'Brien, 1997; O'Brien & Stelling, 2011; WHO GLASS 2015, 2020; ECDC EARS-Net 2022).

WHONET/SaTScan (Kulldorff, 1997, 2005) addresses spatial clustering. EARS-Net addresses aggregate national trends. GLASS addresses global priority pathogens. None of these systems implements prospective facility-level binomial CUSUM with automated Phase I eligibility gating.

**AMR Sentinel's position:**
AMR Sentinel operates at a layer below and complementary to these national/global systems — the facility or laboratory level, with daily-to-monthly granularity. This positioning is accurate and well-supported.

---

## 2. Gap-by-Gap Analysis

### G1. Fixed thresholds behave poorly across heterogeneous laboratory baselines

| Dimension | Assessment |
|:---|:---|
| Prior art supporting the gap | Benneyan (1998); Woodall (2006); Morton et al. (2001); Righi et al. (2017) |
| Supporting AMR Sentinel evidence | Scenario 12: FAR 34.62% under heterogeneous baselines; Scenario 2 (high baseline): 100% permanent alert |
| Existing approaches addressing it | Laboratory-specific CUSUM (Righi et al., 2017 uses facility-specific lambda_0); WHONET uses historical reference rates per lab |
| What remains | Quantitative empirical benchmarking across a systematic scenario suite (the M6 contribution) |
| Gap type | **Empirical evaluation contribution** — confirming and quantifying a known problem |

### G2. Sequential detectors can be undermined by contaminated calibration periods

| Dimension | Assessment |
|:---|:---|
| Prior art supporting the gap | Woodall (2006) — theoretical statement; Jensen et al. (2006) [UNVERIFIED]; Righi et al. (2017) — acknowledged but not addressed |
| Supporting AMR Sentinel evidence | M4: 46.0% sensitivity under early contamination; M6 Scenario 6: 100% contamination admission by unscreened CUSUM |
| Existing approaches addressing it | Phase I analysis (Woodall, 2006) — conceptually. Manual expert review (Righi et al.). No automated gate found in reviewed literature |
| What remains | Automated gate architecture; whether this reduces to known methods in practice |
| Gap type | **Engineering integration + potential methodological contribution (Types B/D)** |

### G3. Baseline eligibility decisions affect network monitoring coverage

| Dimension | Assessment |
|:---|:---|
| Prior art supporting the gap | Coverage as a concept is established; formal co-primary reporting is not in reviewed literature |
| Supporting AMR Sentinel evidence | M6: Gated CUSUM coverage 79.20%; coverage × S_cond = S_overall documented across 15 scenarios |
| Existing approaches addressing it | None found in reviewed literature that explicitly reports C as a co-primary metric alongside S_cond |
| What remains | Whether commercial surveillance platforms already implement and report this |
| Gap type | **Empirical evaluation contribution + potential documentation standard (Type C/D)** |

### G4. Missing reports and volume variability affect detection reliability

| Dimension | Assessment |
|:---|:---|
| Prior art supporting the gap | Benneyan (1998); Woodall (2006) — general; binomial likelihood conditioning is established |
| Supporting AMR Sentinel evidence | Scenarios 7, 9, 10, 11, 14 — empirical characterization across five distinct conditions |
| Existing approaches addressing it | Binomial CUSUM naturally handles variable n_t; Poisson models less so |
| What remains | MNAR scenario (Scenario 11) — informative censoring when missingness is correlated with resistance; this is a genuinely difficult statistical problem not fully resolved |
| Gap type | **Empirical evaluation (Type C)** for MCAR/MAR; **open methodological issue (Type D)** for MNAR |

### G5. Sensitivity without coverage and false alarm reporting obscures operational trade-offs

| Dimension | Assessment |
|:---|:---|
| Prior art supporting the gap | Sonesson & Bock (2003) review ARL metrics; Fricker (2013) covers detection performance evaluation. Formal C × S_cond decomposition is not found in reviewed papers |
| Supporting AMR Sentinel evidence | M6: Gated CUSUM S_cond = 95.87% vs S_overall = 80.38% — 15.5 pp gap; demonstrates that reporting only S_cond overstates network protection |
| Existing approaches addressing it | Standard epidemiological sensitivity/specificity reporting; none explicitly decouples coverage and conditional sensitivity in AMR surveillance context |
| What remains | Whether this decomposition is claimed as novel elsewhere |
| Gap type | **Empirical evaluation and documentation contribution (Type C)** |

### G6. External public AST datasets lack verified testing-laboratory provenance

| Dimension | Assessment |
|:---|:---|
| Prior art supporting the gap | Limmathurotsakul et al. (2019) — referral bias and diagnostic stewardship gaps in LMIC surveillance; Diallo et al. (2020) — survey of AMR surveillance systems identifying data gaps |
| Supporting AMR Sentinel evidence | M7.2: 0.00% verified testing laboratory identifiers in 7,219 NCBI records |
| Existing approaches addressing it | None that formally audit laboratory provenance at the individual record level in a public sequence database |
| What remains | Whether the specific provenance audit methodology is applicable to other databases |
| Gap type | **Empirical evaluation contribution (Type C)** — definitive empirical demonstration for a specific database; methodological framework for provenance auditing is a potential contribution |

---

## 3. Novelty Limitations

The following limitations restrict AMR Sentinel's novelty claims:

1. **Phase I/Phase II taxonomy is not novel.** Woodall (2006) is the established reference. AMR Sentinel's implementation is an application of Woodall's taxonomy, not an extension of it.

2. **Binomial CUSUM is not novel.** Lucas (1982) and Hawkins & Olwell (1998) established the theory. Righi et al. (2017) demonstrated application to hospital MDR bacteria.

3. **Fixed-threshold failure is a known result.** The mathematical failure of fixed thresholds under heterogeneous baselines is documented (Benneyan, 1998; Woodall, 2006). Empirical confirmation is not mathematical innovation.

4. **Coverage × Sensitivity decomposition is conditional probability.** The identity S_overall = C × S_cond is mathematically trivial. What is not trivial is demonstrating its practical significance across a systematic benchmark — but this is a documentation/evaluation contribution.

5. **The novelty of the three-state gate remains unverified.** Commercial LIS/HIS vendors may already implement equivalent eligibility logic. The reviewed literature does not disprove this.

6. **MNAR handling is unresolved.** Scenario 11 (resistance-correlated missingness) is not mathematically resolved by the current implementation; Z=0 on missing months does not account for informative censoring.

---

## 4. Remaining Open Questions

1. **Is the three-state baseline eligibility gate novel as a published method?** Determination requires a broader literature search beyond the sources in references.bib, including commercial surveillance system documentation.

2. **Does reporting C alongside S_cond constitute a new standard?** This depends on whether existing surveillance evaluation papers implicitly or explicitly do the same.

3. **Can MNAR missingness be addressed within the binomial CUSUM framework?** This is a genuine open methodological question. The current implementation (Z=0 on missing months) is a principled null increment but does not account for informative absence.

4. **What is the actual novelty boundary between AMR Sentinel and Righi et al. (2017)?** Both apply CUSUM to hospital resistance monitoring. AMR Sentinel adds: (a) binomial vs Poisson formulation, (b) automated baseline eligibility gating, (c) coverage-stratified reporting. Whether these additions constitute a significant methodological advance beyond Righi et al. requires careful positioning.

5. **How robust are the benchmark findings to the choice of synthetic data model?** All results use the NegativeBinomial/Beta-distributed synthetic generator. Real laboratory data may exhibit different distributional properties, rendering some scenario findings optimistic or pessimistic.

