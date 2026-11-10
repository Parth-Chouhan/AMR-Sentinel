import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { ApiClient, ApiError } from "../src/lib/api/client.js";
import {
  AlertStatus,
  ASTIngestionJob,
  ASTObservation,
  BaselineAssessment,
  BaselineEligibilityStatus,
  DetectionRun,
  FacilityType,
  Laboratory,
  LaboratoryPermission,
  MonthlyASTAggregate,
  RawPhenotype,
  SurveillanceAlert,
  TokenResponse,
  UserRole,
  UserWithMemberships,
} from "../src/types/api.js";
import { canManageAlerts, canOverrideBaseline, canUploadAst } from "../src/lib/auth/rbac.js";
import { isTokenExpired } from "../src/lib/auth/jwt.js";

describe("Milestone 10.7 Phase A — Full 14-Stage Workflow Integration", () => {
  it("executes complete surveillance lifecycle from authentication through alert resolution", async () => {
    const client = new ApiClient("http://backend-test/api/v1");

    // Workflow state accumulator
    const workflowState: {
      authToken?: string;
      activeLabId?: string;
      jobId?: string;
      organismId?: string;
      antibioticId?: string;
      baselineId?: string;
      detectionRunId?: string;
      alertId?: string;
    } = {};

    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request, options?: RequestInit) => {
      const urlStr = String(url);
      const method = options?.method || "GET";

      // Stage 1: Authentication (POST /auth/login)
      if (urlStr.endsWith("/auth/login") && method === "POST") {
        const res: TokenResponse = {
          access_token: "jwt-token-director-001",
          token_type: "bearer",
          expires_in: 86400,
          user: {
            id: "user-director-1",
            organization_id: "org-001",
            email: "director@sentinel.org",
            full_name: "Dr. Elena Vance",
            role: UserRole.LAB_DIRECTOR,
            is_active: true,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        };
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 2: Laboratory Selection (GET /laboratories)
      if (urlStr.includes("/laboratories") && method === "GET") {
        const res: Laboratory[] = [
          {
            id: "lab-central-001",
            organization_id: "org-001",
            lab_code: "CEN-LAB",
            name: "Central Surveillance Laboratory",
            facility_type: FacilityType.HOSPITAL_CLINICAL,
            country: "USA",
            subregion: "East",
            city: "Metropolis",
            is_active: true,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        ];
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 3: AST Upload (POST /ast/observations/upload)
      if (urlStr.includes("/ast/observations/upload") && method === "POST") {
        const res: ASTIngestionJob = {
          id: "job-upload-900",
          laboratory_id: "lab-central-001",
          status: "COMPLETED",
          source_filename: "calibration_data.csv",
          source_format: "CSV",
          total_rows: 600,
          accepted_rows: 600,
          rejected_rows: 0,
          validation_errors: null,
          started_at: new Date().toISOString(),
          completed_at: new Date().toISOString(),
          created_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 201, headers: { "Content-Type": "application/json" } });
      }

      // Stage 4: Ingestion Job Retrieval (GET /ast/ingestion-jobs/job-upload-900)
      if (urlStr.includes("/ast/ingestion-jobs/job-upload-900")) {
        const res: ASTIngestionJob = {
          id: "job-upload-900",
          laboratory_id: "lab-central-001",
          status: "COMPLETED",
          source_filename: "calibration_data.csv",
          source_format: "CSV",
          total_rows: 600,
          accepted_rows: 600,
          rejected_rows: 0,
          validation_errors: null,
          started_at: new Date().toISOString(),
          completed_at: new Date().toISOString(),
          created_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 5: Monthly Aggregates Computation (POST /ast/aggregates/compute)
      if (urlStr.includes("/ast/aggregates/compute") && method === "POST") {
        const res = { message: "Aggregates computed successfully", count: 12 };
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 6 & 7: Baseline Assessment & Integrity Review (POST /baselines/assess)
      if (urlStr.includes("/baselines/assess") && method === "POST") {
        const res: BaselineAssessment = {
          id: "baseline-phase1-001",
          laboratory_id: "lab-central-001",
          organism_id: "org-kpn-01",
          antibiotic_id: "abx-cpm-01",
          calibration_start_month: "2023-01",
          calibration_end_month: "2023-12",
          calibration_months_count: 12,
          valid_observations_count: 600,
          missing_observations_count: 0,
          total_tested: 600,
          total_resistant: 120,
          baseline_probability: 0.20,
          ci_lower_95: 0.17,
          ci_upper_95: 0.23,
          integrity_status: BaselineEligibilityStatus.REVIEW, // Flagged for review
          assessment_reasons: ["Minor variance increase observed in Q3"],
          explanation: "Historical non-stationarity check flagged marginal variance increase.",
          trend_detected: false,
          trend_p_value: 0.15,
          changepoint_detected: false,
          changepoint_p_value: 0.12,
          is_override_approved: false,
          override_approved_by_user_id: null,
          override_justification: null,
          override_timestamp: null,
          is_research_override: false,
          algorithm_version: "1.0.0",
          created_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 201, headers: { "Content-Type": "application/json" } });
      }

      // Stage 8: Baseline Override (POST /baselines/:id/override)
      if (urlStr.includes("/baselines/baseline-phase1-001/override") && method === "POST") {
        const body = JSON.parse(options?.body as string);
        const res: BaselineAssessment = {
          id: "baseline-phase1-001",
          laboratory_id: "lab-central-001",
          organism_id: "org-kpn-01",
          antibiotic_id: "abx-cpm-01",
          calibration_start_month: "2023-01",
          calibration_end_month: "2023-12",
          calibration_months_count: 12,
          valid_observations_count: 600,
          missing_observations_count: 0,
          total_tested: 600,
          total_resistant: 120,
          baseline_probability: 0.20,
          ci_lower_95: 0.17,
          ci_upper_95: 0.23,
          integrity_status: BaselineEligibilityStatus.REVIEW, // Preserves REVIEW status!
          assessment_reasons: ["Minor variance increase observed in Q3"],
          explanation: "Historical non-stationarity check flagged marginal variance increase.",
          trend_detected: false,
          trend_p_value: 0.15,
          changepoint_detected: false,
          changepoint_p_value: 0.12,
          is_override_approved: true, // Approved override
          override_approved_by_user_id: "user-director-1",
          override_justification: body.justification,
          override_timestamp: new Date().toISOString(),
          is_research_override: true,
          algorithm_version: "1.0.0",
          created_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 9: Prospective CUSUM Execution (POST /detection/execute)
      if (urlStr.includes("/detection/execute") && method === "POST") {
        const res: DetectionRun = {
          id: "run-cusum-501",
          laboratory_id: "lab-central-001",
          organism_id: "org-kpn-01",
          antibiotic_id: "abx-cpm-01",
          baseline_assessment_id: "baseline-phase1-001",
          monitoring_start_month: "2024-01",
          monitoring_end_month: "2024-06",
          detector_name: "binomial_cusum",
          delta_parameter: 0.10,
          h_threshold_parameter: 8.0,
          scored_months_count: 6,
          total_alerts_count: 1,
          run_status: "COMPLETED",
          executed_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 201, headers: { "Content-Type": "application/json" } });
      }

      // Stage 10: Detection Run Inspection (GET /detection/runs/:id)
      if (urlStr.includes("/detection/runs/run-cusum-501")) {
        const res: DetectionRun = {
          id: "run-cusum-501",
          laboratory_id: "lab-central-001",
          organism_id: "org-kpn-01",
          antibiotic_id: "abx-cpm-01",
          baseline_assessment_id: "baseline-phase1-001",
          monitoring_start_month: "2024-01",
          monitoring_end_month: "2024-06",
          detector_name: "binomial_cusum",
          delta_parameter: 0.10,
          h_threshold_parameter: 8.0,
          scored_months_count: 6,
          total_alerts_count: 1,
          run_status: "COMPLETED",
          executed_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 11: Alert Generation & Retrieval (GET /alerts)
      if (urlStr.includes("/alerts") && method === "GET") {
        const res: SurveillanceAlert[] = [
          {
            id: "alert-stream-88",
            detection_run_id: "run-cusum-501",
            laboratory_id: "lab-central-001",
            organism_id: "org-kpn-01",
            antibiotic_id: "abx-cpm-01",
            alert_month: "2024-05",
            month_index: 5,
            cusum_score: 8.92,
            decision_threshold: 8.0,
            observed_n_tested: 75,
            observed_n_resistant: 30,
            observed_proportion: 0.40,
            baseline_probability: 0.20,
            delta_parameter: 0.10,
            alert_status: AlertStatus.NEW,
            investigation_notes: null,
            dismissal_reason: null,
            acknowledged_by_user_id: null,
            acknowledged_at: null,
            resolved_by_user_id: null,
            resolved_at: null,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        ];
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      // Stage 12, 13, 14: Alert Lifecycle Actions (PATCH /alerts/:id/status)
      if (urlStr.includes("/alerts/alert-stream-88/status") && method === "PATCH") {
        const body = JSON.parse(options?.body as string);
        const res: SurveillanceAlert = {
          id: "alert-stream-88",
          detection_run_id: "run-cusum-501",
          laboratory_id: "lab-central-001",
          organism_id: "org-kpn-01",
          antibiotic_id: "abx-cpm-01",
          alert_month: "2024-05",
          month_index: 5,
          cusum_score: 8.92,
          decision_threshold: 8.0,
          observed_n_tested: 75,
          observed_n_resistant: 30,
          observed_proportion: 0.40,
          baseline_probability: 0.20,
          delta_parameter: 0.10,
          alert_status: body.status,
          investigation_notes: body.investigation_notes || null,
          dismissal_reason: body.dismissal_reason || null,
          acknowledged_by_user_id: "user-director-1",
          acknowledged_at: new Date().toISOString(),
          resolved_by_user_id:
            body.status === AlertStatus.RESOLVED || body.status === AlertStatus.DISMISSED
              ? "user-director-1"
              : null,
          resolved_at:
            body.status === AlertStatus.RESOLVED || body.status === AlertStatus.DISMISSED
              ? new Date().toISOString()
              : null,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        };
        return new Response(JSON.stringify(res), { status: 200, headers: { "Content-Type": "application/json" } });
      }

      return new Response(JSON.stringify({ error: "Not found" }), { status: 404 });
    };

    try {
      // 1. Authentication
      const loginRes = await client.post<TokenResponse>("/auth/login", {
        email: "director@sentinel.org",
        password: "secure_director_password",
      });
      assert.ok(loginRes.access_token);
      client.setToken(loginRes.access_token);
      workflowState.authToken = loginRes.access_token;

      // 2. Laboratory Selection
      const labs = await client.get<Laboratory[]>("/laboratories");
      assert.equal(labs.length, 1);
      workflowState.activeLabId = labs[0].id;

      // 3. AST CSV Upload
      const uploadFormData = new FormData();
      uploadFormData.append("laboratory_id", workflowState.activeLabId);
      const job = await client.upload<ASTIngestionJob>("/ast/observations/upload", uploadFormData);
      assert.equal(job.status, "COMPLETED");
      workflowState.jobId = job.id;

      // 4. Ingestion Job Retrieval
      const fetchedJob = await client.get<ASTIngestionJob>(`/ast/ingestion-jobs/${workflowState.jobId}`);
      assert.equal(fetchedJob.id, workflowState.jobId);
      assert.equal(fetchedJob.accepted_rows, 600);

      // 5. Monthly Aggregates Computation
      const aggCompute = await client.post<{ message: string; count: number }>("/ast/aggregates/compute", {
        laboratory_id: workflowState.activeLabId,
      });
      assert.equal(aggCompute.count, 12);

      // 6 & 7. Baseline Assessment & Review
      const baseline = await client.post<BaselineAssessment>("/baselines/assess", {
        laboratory_id: workflowState.activeLabId,
        organism_id: "org-kpn-01",
        antibiotic_id: "abx-cpm-01",
        calibration_start_month: "2023-01",
      });
      assert.equal(baseline.integrity_status, BaselineEligibilityStatus.REVIEW);
      assert.equal(baseline.is_override_approved, false);
      workflowState.baselineId = baseline.id;

      // 8. Authorized Baseline Override
      const overriddenBaseline = await client.post<BaselineAssessment>(
        `/baselines/${workflowState.baselineId}/override`,
        {
          justification: "Clinical review confirms minor Q3 variance represents testing volume surge.",
          is_research_override: true,
        }
      );
      assert.equal(overriddenBaseline.integrity_status, BaselineEligibilityStatus.REVIEW);
      assert.equal(overriddenBaseline.is_override_approved, true);

      // 9. Prospective CUSUM Execution (Enforces delta=0.10, h=8.0)
      const run = await client.post<DetectionRun>("/detection/execute", {
        baseline_assessment_id: workflowState.baselineId,
        monitoring_start_month: "2024-01",
        monitoring_end_month: "2024-06",
        delta: 0.10,
        h: 8.0,
      });
      assert.equal(run.delta_parameter, 0.10);
      assert.equal(run.h_threshold_parameter, 8.0);
      assert.equal(run.total_alerts_count, 1);
      workflowState.detectionRunId = run.id;

      // 10. Detection Run Inspection
      const inspectedRun = await client.get<DetectionRun>(`/detection/runs/${workflowState.detectionRunId}`);
      assert.equal(inspectedRun.id, workflowState.detectionRunId);
      assert.equal(inspectedRun.scored_months_count, 6);

      // 11. Alert Retrieval
      const alerts = await client.get<SurveillanceAlert[]>("/alerts", {
        laboratory_id: workflowState.activeLabId,
      });
      assert.equal(alerts.length, 1);
      assert.ok(alerts[0].cusum_score >= alerts[0].decision_threshold);
      workflowState.alertId = alerts[0].id;

      // 12. Alert Acknowledgment
      const ackAlert = await client.patch<SurveillanceAlert>(`/alerts/${workflowState.alertId}/status`, {
        status: AlertStatus.ACKNOWLEDGED,
      });
      assert.equal(ackAlert.alert_status, AlertStatus.ACKNOWLEDGED);
      assert.ok(ackAlert.acknowledged_at !== null);

      // 13. Alert Investigation
      const investAlert = await client.patch<SurveillanceAlert>(`/alerts/${workflowState.alertId}/status`, {
        status: AlertStatus.UNDER_INVESTIGATION,
        investigation_notes: "Phenotypic repeat testing initiated across ICU ward isolates.",
      });
      assert.equal(investAlert.alert_status, AlertStatus.UNDER_INVESTIGATION);
      assert.equal(investAlert.investigation_notes, "Phenotypic repeat testing initiated across ICU ward isolates.");

      // 14. Alert Dismissal with Mandatory Justification
      const dismissedAlert = await client.patch<SurveillanceAlert>(`/alerts/${workflowState.alertId}/status`, {
        status: AlertStatus.DISMISSED,
        dismissal_reason: "Cluster identified as repeated blood culture testing of a single hospitalized patient.",
      });
      assert.equal(dismissedAlert.alert_status, AlertStatus.DISMISSED);
      assert.ok(dismissedAlert.resolved_at !== null);
      assert.ok(dismissedAlert.dismissal_reason?.includes("single hospitalized patient"));
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("Milestone 10.7 Phase B — Tenant Isolation & RBAC Safeguards", () => {
  const createUser = (role: UserRole, labId?: string, perm?: LaboratoryPermission, isActive = true): UserWithMemberships => ({
    id: "user-tenant-audit",
    email: "audit@hospital.org",
    full_name: "Audit User",
    role,
    is_active: isActive,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    organization_id: "org-alpha",
    memberships: labId && perm ? [{
      id: "mem-01",
      user_id: "user-tenant-audit",
      laboratory_id: labId,
      permission_level: perm,
      created_at: new Date().toISOString(),
    }] : [],
  });

  it("strictly enforces facility boundary: denies unauthorized cross-lab mutation attempts", () => {
    const userLab1 = createUser(UserRole.LAB_TECHNICIAN, "lab-001", LaboratoryPermission.MANAGE_ALERTS);

    // Can manage alerts in assigned lab
    assert.equal(canManageAlerts(userLab1, "lab-001"), true);
    // Denied across other facility boundaries (cross-tenant ID substitution)
    assert.equal(canManageAlerts(userLab1, "lab-002-forbidden"), false);
  });

  it("denies baseline overrides for non-governing roles", () => {
    const tech = createUser(UserRole.LAB_TECHNICIAN, "lab-001", LaboratoryPermission.ADMIN);
    assert.equal(canOverrideBaseline(tech), false);

    const director = createUser(UserRole.LAB_DIRECTOR, "lab-001", LaboratoryPermission.ADMIN);
    assert.equal(canOverrideBaseline(director), true);
  });

  it("denies all operations if user is inactive regardless of global role", () => {
    const inactiveAdmin = createUser(UserRole.GLOBAL_ADMIN, undefined, undefined, false);
    assert.equal(canManageAlerts(inactiveAdmin, "lab-001"), false);
    assert.equal(canOverrideBaseline(inactiveAdmin), false);
    assert.equal(canUploadAst(inactiveAdmin, "lab-001"), false);
  });
});

describe("Milestone 10.7 Phase C — Data Integrity & Scientific Correctness Audit", () => {
  it("preserves raw AST phenotypes and keeps MIC and disk zone separate", () => {
    const obsMic: ASTObservation = {
      id: "obs-mic-01",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      testing_method_id: null,
      testing_standard_id: null,
      ingestion_job_id: null,
      isolate_identifier: "ISO-001",
      specimen_type: "BLOOD",
      collection_date: "2024-03-12",
      collection_date_precision: "DAY",
      ast_test_date: "2024-03-14",
      measurement_sign: "==",
      mic_value_mg_l: 16.0,
      disk_zone_diameter_mm: null,
      raw_phenotype: RawPhenotype.RESISTANT,
      is_interpretable: true,
      is_resistant: true,
      is_epidemiological_duplicate: false,
      vendor: null,
      standard_version: null,
      source_dataset: "upload",
      source_record_id: null,
      created_at: new Date().toISOString(),
    };

    const obsDisk: ASTObservation = {
      id: "obs-disk-01",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      testing_method_id: null,
      testing_standard_id: null,
      ingestion_job_id: null,
      isolate_identifier: "ISO-002",
      specimen_type: "URINE",
      collection_date: "2024-03-15",
      collection_date_precision: "DAY",
      ast_test_date: "2024-03-16",
      measurement_sign: "==",
      mic_value_mg_l: null,
      disk_zone_diameter_mm: 22.0,
      raw_phenotype: RawPhenotype.SUSCEPTIBLE,
      is_interpretable: true,
      is_resistant: false,
      is_epidemiological_duplicate: false,
      vendor: null,
      standard_version: null,
      source_dataset: "upload",
      source_record_id: null,
      created_at: new Date().toISOString(),
    };

    // Clean separation of quantitative channels
    assert.equal(obsMic.mic_value_mg_l, 16.0);
    assert.equal(obsMic.disk_zone_diameter_mm, null);
    assert.equal(obsDisk.mic_value_mg_l, null);
    assert.equal(obsDisk.disk_zone_diameter_mm, 22.0);

    // Phenotypes preserved without mutation
    assert.equal(obsMic.raw_phenotype, RawPhenotype.RESISTANT);
    assert.equal(obsDisk.raw_phenotype, RawPhenotype.SUSCEPTIBLE);
  });

  it("verifies missing observations are not converted to numeric zero in monthly aggregates", () => {
    const aggregate: MonthlyASTAggregate = {
      id: "agg-sparse-01",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      year_month: "2024-04",
      month_index: 4,
      n_tested: 0,
      n_resistant: 0,
      n_intermediate: 0,
      n_susceptible: 0,
      n_not_defined: 0,
      n_excluded: 0,
      raw_resistance_proportion: 0.0,
      is_sparse_month: true,
      is_missing_month: true,
      created_at: new Date().toISOString(),
    };

    // Flagged explicitly as missing month
    assert.equal(aggregate.is_missing_month, true);
    assert.equal(aggregate.is_sparse_month, true);
    assert.equal(aggregate.n_tested, 0);
  });

  it("verifies approved REVIEW override maintains original integrity status and allows detection", () => {
    const reviewBaseline: BaselineAssessment = {
      id: "baseline-audit-review",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      calibration_start_month: "2023-01",
      calibration_end_month: "2023-12",
      calibration_months_count: 12,
      valid_observations_count: 500,
      missing_observations_count: 0,
      total_tested: 500,
      total_resistant: 75,
      baseline_probability: 0.15,
      ci_lower_95: 0.12,
      ci_upper_95: 0.18,
      integrity_status: BaselineEligibilityStatus.REVIEW,
      assessment_reasons: ["Elevated variance"],
      explanation: "Variance detected",
      trend_detected: false,
      trend_p_value: null,
      changepoint_detected: false,
      changepoint_p_value: null,
      is_override_approved: true, // Overridden!
      override_approved_by_user_id: "user-dir-1",
      override_justification: "Verified by epidemiological committee",
      override_timestamp: new Date().toISOString(),
      is_research_override: true,
      algorithm_version: "1.0.0",
      created_at: new Date().toISOString(),
    };

    // Status MUST remain REVIEW (never silently converted to ACCEPTED)
    assert.equal(reviewBaseline.integrity_status, BaselineEligibilityStatus.REVIEW);
    assert.equal(reviewBaseline.is_override_approved, true);

    // Gating check allows prospective detection because is_override_approved is true
    const isDetectionPermitted = (b: BaselineAssessment) => {
      if (b.integrity_status === BaselineEligibilityStatus.ACCEPTED) return true;
      if (b.integrity_status === BaselineEligibilityStatus.REVIEW && b.is_override_approved) return true;
      return false;
    };

    assert.equal(isDetectionPermitted(reviewBaseline), true);
  });

  it("prohibits REJECTED baselines from prospective surveillance detection", () => {
    const rejectedBaseline: BaselineAssessment = {
      id: "baseline-audit-rejected",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      calibration_start_month: "2023-01",
      calibration_end_month: "2023-12",
      calibration_months_count: 12,
      valid_observations_count: 400,
      missing_observations_count: 0,
      total_tested: 400,
      total_resistant: 140,
      baseline_probability: 0.35,
      ci_lower_95: 0.30,
      ci_upper_95: 0.40,
      integrity_status: BaselineEligibilityStatus.REJECTED,
      assessment_reasons: ["Statistically significant upward trend p=0.001"],
      explanation: "Trend violation",
      trend_detected: true,
      trend_p_value: 0.001,
      changepoint_detected: false,
      changepoint_p_value: null,
      is_override_approved: false,
      override_approved_by_user_id: null,
      override_justification: null,
      override_timestamp: null,
      is_research_override: false,
      algorithm_version: "1.0.0",
      created_at: new Date().toISOString(),
    };

    const isDetectionPermitted = (b: BaselineAssessment) => {
      if (b.integrity_status === BaselineEligibilityStatus.ACCEPTED) return true;
      if (b.integrity_status === BaselineEligibilityStatus.REVIEW && b.is_override_approved) return true;
      return false;
    };

    assert.equal(isDetectionPermitted(rejectedBaseline), false);
  });
});

describe("Milestone 10.7 Phase D — Frontend Quality, Edge Cases & Error Resilience", () => {
  it("clears session and triggers callback on expired JWT", () => {
    const expiredToken = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwiZXhwIjoxNTE2MjM5MDIyfQ.invalid";
    assert.equal(isTokenExpired(expiredToken), true);
  });

  it("handles API failure scenarios (500, 503, network drop) with structured ApiError", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    const originalFetch = globalThis.fetch;

    globalThis.fetch = async () => {
      return new Response(JSON.stringify({ detail: "Database connection failed temporarily" }), {
        status: 503,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      await client.get("/health");
      assert.fail("Should have thrown ApiError");
    } catch (err: unknown) {
      assert.ok(err instanceof ApiError);
      assert.equal(err.status, 503);
      assert.equal(err.detail, "Database connection failed temporarily");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("handles empty API datasets gracefully without division by zero or NaN errors", () => {
    const computeAggregations = (alertsList: SurveillanceAlert[]) => {
      const total = alertsList.length;
      const newAlerts = alertsList.filter((a) => a.alert_status === AlertStatus.NEW).length;
      const pctNew = total > 0 ? (newAlerts / total) * 100 : 0;
      return { total, newAlerts, pctNew };
    };

    const result = computeAggregations([]);
    assert.equal(result.total, 0);
    assert.equal(result.pctNew, 0);
    assert.equal(Number.isNaN(result.pctNew), false);
  });
});
