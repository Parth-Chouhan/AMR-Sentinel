# AMR Sentinel — Milestone 9.1
## Detection Engine Integration: Operationalizing the Statistical Surveillance Kernel

**Document:** `docs/architecture/detection_engine_integration.md`  
**Milestone:** 9.1 — Software Architecture Audit  
**Date:** November 2026  
**Status:** Completed  
**Integration Boundary:** Connects Application Service Layer to existing validated modules in `src/`.  

---

## 1. Integration Objective & Philosophy

The statistical detection kernel in AMR Sentinel comprises:
- `src/detector_cusum.py` (`CUSUMDetector`, `CUSUMDetectorConfig`)
- `src/baseline_integrity.py` (`BaselineIntegrityEngine`, `BaselineIntegrityConfig`)
- `src/baseline_estimator.py` (`BaselineResult`, `BaselineStatus`, `WilsonScoreInterval`)

These modules have been validated through 269 automated regression tests, 450 paired multi-seed benchmark evaluations, and stress testing across 15 operational failure modes.

**Primary Integration Principle:**  
The statistical modules in `src/` are treated as an **autonomous, uncorrupted numerical library**. The application layer prepares input data structures, invokes the engine via its documented public API, and maps returned dataclasses to persistent relational database entities. **No algorithmic code inside `src/` is modified or rewritten.**

---

## 2. End-to-End Surveillance Workflow

```mermaid
flowchart TD
    subgraph S1 ["1. Ingestion & Validation"]
        RawAST["Raw AST Feed<br/>(CSV / LIS HL7 / API Batch)"] --> ValidateAST["Ingestion Validation<br/>(Pydantic & AST Schema Rules)"]
        ValidateAST --> Deduplicate["Isolate Deduplication<br/>(30-day window check)"]
        Deduplicate --> SaveObservations[("ast_observations Table")]
    end

    subgraph S2 ["2. Aggregation & Rollup"]
        SaveObservations --> RollupService["Monthly Rollup Service<br/>(Groups by lab, organism, drug, month)"]
        RollupService --> SaveAggregates[("monthly_ast_aggregates Table")]
    end

    subgraph S3 ["3. Phase I Baseline Assessment"]
        SaveAggregates --> ExtractCalib["Extract Historical Window<br/>(Months 1 to 12)"]
        ExtractCalib --> FormatCalibDF["Construct Calibration DataFrame<br/>(lab_id, month, n_tested, n_resistant)"]
        FormatCalibDF --> BaselineEngine["BaselineIntegrityEngine.evaluate_all()<br/>(src/baseline_integrity.py)"]
        BaselineEngine --> Screening{"Integrity Screening<br/>Volume: N >= 100, T >= 6<br/>Davies GLR Changepoint: p >= 0.05<br/>Logistic Trend: p >= 0.05"}
        Screening -->|All Pass| AccStatus["ACCEPTED"]
        Screening -->|0.01 <= p < 0.05| RevStatus["REVIEW"]
        Screening -->|p < 0.01 or Insufficient| RejStatus["REJECTED"]
        AccStatus --> SaveBaseline[("baseline_assessments Table")]
        RevStatus --> SaveBaseline
        RejStatus --> SaveBaseline
    end

    subgraph S4 ["4. Phase II Sequential Monitoring"]
        SaveBaseline --> GatingCheck{"Baseline Gating Check"}
        GatingCheck -->|ACCEPTED| InitCUSUM["Initialize CUSUMDetector<br/>(delta=0.10, h=8.0, p0 from baseline)"]
        GatingCheck -->|REVIEW + Override Approved| InitCUSUM
        GatingCheck -->|REVIEW (No Override)| SkipMonitor["Skip Monitoring (Flagged for Review)"]
        GatingCheck -->|REJECTED| ProhibitMonitor["Prohibit Monitoring (Coverage Excluded)"]
        
        InitCUSUM --> ExtractMon["Extract Prospective Monthly Stream<br/>(Month > 12)"]
        ExtractMon --> FormatMonDF["Construct Monitoring DataFrame<br/>(lab_id, month, n_tested, n_resistant)"]
        FormatMonDF --> CUSUMDetect["CUSUMDetector.detect()<br/>(src/detector_cusum.py)"]
        CUSUMDetect --> Accumulate["Accumulate LLR Increments<br/>Z = r ln(p1/p0) + (n-r) ln((1-p1)/(1-p0))<br/>Missing month (n=0) -> Z = 0"]
        Accumulate --> ThresholdCheck{"S_t >= h (8.0)?"}
        ThresholdCheck -->|Yes| RaiseAlert["Raise SurveillanceAlert<br/>(Status = NEW)"]
        ThresholdCheck -->|No| NormalState["In-Control State (S_t < 8.0)"]
        
        RaiseAlert --> SaveAlerts[("surveillance_alerts Table")]
        NormalState --> SaveRun[("detection_runs Table")]
        RaiseAlert --> SaveRun
    end

    subgraph S5 ["5. Surveillance Management & Review"]
        SaveAlerts --> AlertLifecycle["Alert Management Service<br/>(ACKNOWLEDGED -> INVESTIGATION)"]
        SaveBaseline --> ReviewWorkflow["Epidemiological Review Portal<br/>(Audit & Override for REVIEW baselines)"]
    end
```

---

## 3. Data Transformation and Adapter Interfaces

### 3.1 Adapting Database Entities to Engine Inputs
The statistical detector expects an input `pandas.DataFrame` with strictly four required columns:
- `lab_id` (str)
- `month` (int, continuous sequential index $t \in [0, T_{\max}]$)
- `n_tested` (int, non-negative count)
- `n_resistant` (int, non-negative count $\le n_{\text{tested}}$)

The `SurveillanceService` queries `monthly_ast_aggregates` for a designated `(laboratory_id, organism_id, antibiotic_id)` target over the desired time window and maps it to the engine input format:

```python
# Adapter logic in app/services/surveillance_service.py
def build_engine_dataframe(
    aggregates: List[MonthlyASTAggregate],
    lab_id_str: str,
) -> pd.DataFrame:
    records = []
    for agg in aggregates:
        records.append({
            "lab_id": lab_id_str,
            "month": agg.month_index,
            "n_tested": agg.n_tested,
            "n_resistant": agg.n_resistant,
        })
    df = pd.DataFrame(records)
    # Ensure correct dtypes
    df["month"] = df["month"].astype(int)
    df["n_tested"] = df["n_tested"].astype(int)
    df["n_resistant"] = df["n_resistant"].astype(int)
    return df
```

### 3.2 Handling Missing Months
If a laboratory failed to report in month $t$, the aggregation service inserts a record into `monthly_ast_aggregates` with `n_tested = 0`, `n_resistant = 0`, and `is_missing_month = True`.
When passed to `CUSUMDetector.detect()`:
- `detector_cusum.py` verifies that $n_t = 0$.
- In accordance with line 157 of `src/detector_cusum.py`, the detector assigns $Z_t = 0.0$ and flags `disposition = "skipped"`.
- The accumulator preserves its state: $S_t = S_{t-1}$.
- This guarantees neutral accumulation without spurious alerts or state loss.

---

## 4. Baseline Assessment Integration

### 4.1 Invoking the Baseline Integrity Engine
The application layer calls `BaselineIntegrityEngine` as follows:

```python
from src.baseline_integrity import BaselineIntegrityEngine, BaselineIntegrityConfig
from src.baseline_estimator import BaselineStatus

class BaselineAssessmentService:
    def __init__(self, db_session):
        self.db = db_session
        self.engine = BaselineIntegrityEngine(
            BaselineIntegrityConfig(
                calibration_months=12,
                min_valid_observations=6,
                min_coverage_pct=75.0,
                min_total_tested=100,
                trend_alpha=0.05,
                changepoint_alpha=0.05,
            )
        )

    def assess_facility(
        self,
        laboratory_id: UUID,
        organism_id: UUID,
        antibiotic_id: UUID,
        start_month_index: int = 0,
        end_month_index: int = 11,
    ) -> BaselineAssessment:
        # 1. Fetch 12-month historical aggregates
        aggs = self.repo.get_aggregates(laboratory_id, organism_id, antibiotic_id, start_month_index, end_month_index)
        calib_df = build_engine_dataframe(aggs, str(laboratory_id))

        # 2. Execute statistical screening
        result_dict = self.engine.evaluate_all(calib_df)
        b_res = result_dict[str(laboratory_id)]

        # 3. Persist assessment entity
        assessment = BaselineAssessment(
            laboratory_id=laboratory_id,
            organism_id=organism_id,
            antibiotic_id=antibiotic_id,
            calibration_start_month=aggs[0].year_month,
            calibration_end_month=aggs[-1].year_month,
            valid_months_count=b_res.valid_months,
            total_isolates_tested=b_res.total_tested,
            total_resistant_isolates=b_res.total_resistant,
            baseline_probability=b_res.baseline_probability,
            ci_lower_95=b_res.confidence_interval.ci_lower if b_res.confidence_interval else 0.0,
            ci_upper_95=b_res.confidence_interval.ci_upper if b_res.confidence_interval else 0.0,
            changepoint_detected=b_res.changepoint_detected,
            trend_detected=b_res.trend_detected,
            integrity_status=b_res.integrity_status.value,  # ACCEPTED, REVIEW, REJECTED
            exclusion_reason=b_res.exclusion_reason,
        )
        self.db.add(assessment)
        self.db.commit()
        return assessment
```

---

## 5. Surveillance Monitoring & Alert Generation

### 5.1 Invoking CUSUM Detection
When prospective monthly data are processed:
1. `SurveillanceMonitoringService` loads the active `BaselineAssessment`.
2. It verifies eligibility:
   - If `integrity_status == "ACCEPTED"`, monitoring proceeds.
   - If `integrity_status == "REVIEW"` and `is_override_approved == True`, monitoring proceeds under override rules.
   - If `integrity_status == "REJECTED"` or unapproved `REVIEW`, monitoring is skipped and logged as unmonitored (preserving coverage tracking).
3. For eligible streams, it initializes `CUSUMDetector` with the baseline probability $\hat{p}_0$ and passes prospective data.
4. For every row where `alert == True`, it creates a `SurveillanceAlert` entity.

### 5.2 Alert State Machine

```mermaid
stateDiagram-v2
    [*] --> NEW: S_t >= 8.0 Exceedance
    NEW --> ACKNOWLEDGED: Clinical/Infection Control Review
    ACKNOWLEDGED --> UNDER_INVESTIGATION: Initiating Ward/Epidemiological Audit
    UNDER_INVESTIGATION --> RESOLVED_OUTBREAK: Confirmed Nosocomial Cluster
    UNDER_INVESTIGATION --> FALSE_ALARM_ARTIFACT: Testing Artifact / Outlier
    RESOLVED_OUTBREAK --> [*]
    FALSE_ALARM_ARTIFACT --> [*]
```

- **`NEW`:** Automated alert raised by CUSUM. Displayed in high-priority inbox.
- **`ACKNOWLEDGED`:** Acknowledged by lab director or epidemiologist within 24 hours.
- **`UNDER_INVESTIGATION`:** Infection control team cross-checks patient locations, ward logs, and AST typing.
- **`RESOLVED_OUTBREAK`:** Outbreak response initiated; source isolated.
- **`FALSE_ALARM_ARTIFACT`:** Investigation concluded that alert was caused by referral bias, testing method switch, or batch artifact.

---

## 6. Scientific Scope Boundary and Non-Clinical Declaration

> [!CAUTION]
> **Strict Operational Boundary:**  
> AMR Sentinel is an **epidemiological surveillance and statistical early-warning engine**.  
> - It does **NOT** provide individual-patient clinical decision support.
> - It does **NOT** recommend antibiotic prescribing choices, dosing regimens, or therapeutic substitutions.
> - Alerts signal potential statistical non-stationarity in facility-level resistance proportions, which serve strictly as an invitation for professional infection-control investigation.
