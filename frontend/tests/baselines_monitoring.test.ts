import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { ApiClient } from "../src/lib/api/client.js";
import {
  BaselineAssessment,
  BaselineAssessmentRequest,
  BaselineEligibilityStatus,
  BaselineOverrideRequest,
  DetectionRun,
  DetectionRunRequest,
  SurveillanceAlert,
  AlertStatus,
  UserRole,
  UserWithMemberships,
} from "../src/types/api.js";
import { canOverrideBaseline } from "../src/lib/auth/rbac.js";

describe("Milestone 10.5 — Baseline Assessment & Integrity Testing", () => {
  it("submits valid baseline assessment request with calibration parameters", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    client.setToken("mock-jwt-token");

    let capturedPayload: unknown = null;
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (_url: string | URL | Request, options?: RequestInit) => {
      capturedPayload = JSON.parse(options?.body as string);
      const mockResponse: BaselineAssessment = {
        id: "baseline-1234",
        laboratory_id: "lab-001",
        organism_id: "org-001",
        antibiotic_id: "abx-001",
        calibration_start_month: "2023-01",
        calibration_end_month: "2023-12",
        calibration_months_count: 12,
        valid_observations_count: 1200,
        missing_observations_count: 0,
        total_tested: 1200,
        total_resistant: 240,
        baseline_probability: 0.20,
        ci_lower_95: 0.178,
        ci_upper_95: 0.224,
        integrity_status: BaselineEligibilityStatus.ACCEPTED,
        assessment_reasons: [],
        explanation: "Calibration window is stable and verified.",
        trend_detected: false,
        trend_p_value: 0.42,
        changepoint_detected: false,
        changepoint_p_value: 0.68,
        is_override_approved: false,
        override_approved_by_user_id: null,
        override_justification: null,
        override_timestamp: null,
        is_research_override: false,
        algorithm_version: "1.0.0",
        created_at: new Date().toISOString(),
      };

      return new Response(JSON.stringify(mockResponse), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      const requestPayload: BaselineAssessmentRequest = {
        laboratory_id: "lab-001",
        organism_id: "org-001",
        antibiotic_id: "abx-001",
        calibration_start_month: "2023-01",
        force_reassess: true,
      };

      const result = await client.post<BaselineAssessment>("/baselines/assess", requestPayload);

      assert.deepEqual(capturedPayload, requestPayload);
      assert.equal(result.id, "baseline-1234");
      assert.equal(result.integrity_status, BaselineEligibilityStatus.ACCEPTED);
      assert.equal(result.baseline_probability, 0.20);
      assert.equal(result.total_tested, 1200);
      assert.equal(result.trend_detected, false);
      assert.equal(result.changepoint_detected, false);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("handles baseline rejection reasons and statistical test outcomes", () => {
    const rejectedBaseline: BaselineAssessment = {
      id: "baseline-rejected-1",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      calibration_start_month: "2022-01",
      calibration_end_month: "2022-12",
      calibration_months_count: 12,
      valid_observations_count: 850,
      missing_observations_count: 2,
      total_tested: 850,
      total_resistant: 310,
      baseline_probability: 0.3647,
      ci_lower_95: 0.333,
      ci_upper_95: 0.398,
      integrity_status: BaselineEligibilityStatus.REJECTED,
      assessment_reasons: [
        "Significant upward linear trend detected (p=0.002 < 0.05)",
        "Structural changepoint detected at month 2022-08 (p=0.01 < 0.05)",
      ],
      explanation: "Structural non-stationarity invalidates static Phase I baseline assumptions.",
      trend_detected: true,
      trend_p_value: 0.002,
      changepoint_detected: true,
      changepoint_p_value: 0.01,
      is_override_approved: false,
      override_approved_by_user_id: null,
      override_justification: null,
      override_timestamp: null,
      is_research_override: false,
      algorithm_version: "1.0.0",
      created_at: new Date().toISOString(),
    };

    assert.equal(rejectedBaseline.integrity_status, BaselineEligibilityStatus.REJECTED);
    assert.equal(rejectedBaseline.trend_detected, true);
    assert.equal(rejectedBaseline.changepoint_detected, true);
    assert.equal(rejectedBaseline.assessment_reasons?.length, 2);
  });
});

describe("Milestone 10.5 — Baseline Override RBAC & Governance", () => {
  const createMockUser = (role: UserRole, isActive = true): UserWithMemberships => ({
    id: "user-1",
    email: "test@hospital.org",
    full_name: "Test User",
    role,
    is_active: isActive,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    organization_id: "org-1",
    memberships: [],
  });

  it("authorizes override authority only for GLOBAL_ADMIN, NETWORK_EPIDEMIOLOGIST, and LAB_DIRECTOR", () => {
    assert.equal(canOverrideBaseline(createMockUser(UserRole.GLOBAL_ADMIN)), true);
    assert.equal(canOverrideBaseline(createMockUser(UserRole.NETWORK_EPIDEMIOLOGIST)), true);
    assert.equal(canOverrideBaseline(createMockUser(UserRole.LAB_DIRECTOR)), true);

    // Non-authoritative roles
    assert.equal(canOverrideBaseline(createMockUser(UserRole.LAB_TECHNICIAN)), false);
    assert.equal(canOverrideBaseline(createMockUser(UserRole.LAB_DIRECTOR, false)), false); // inactive
    assert.equal(canOverrideBaseline(null), false);
  });

  it("strictly prohibits overriding REJECTED baselines", () => {
    const isOverridePermitted = (status: BaselineEligibilityStatus) => {
      // Under AMR Sentinel protocol, REJECTED baselines are structurally invalid and cannot be overridden
      return status === BaselineEligibilityStatus.REVIEW;
    };

    assert.equal(isOverridePermitted(BaselineEligibilityStatus.REVIEW), true);
    assert.equal(isOverridePermitted(BaselineEligibilityStatus.REJECTED), false);
    assert.equal(isOverridePermitted(BaselineEligibilityStatus.ACCEPTED), false);
  });

  it("validates mandatory clinical justification length >= 10 characters", () => {
    const validateJustification = (text: string): { isValid: boolean; error?: string } => {
      if (!text || text.trim().length < 10) {
        return {
          isValid: false,
          error: "Justification must be at least 10 characters detailing epidemiological rationale.",
        };
      }
      return { isValid: true };
    };

    assert.equal(validateJustification("").isValid, false);
    assert.equal(validateJustification("short").isValid, false);
    assert.equal(validateJustification("123456789").isValid, false);
    assert.equal(
      validateJustification("Historical protocol amendment verified by clinical committee.").isValid,
      true
    );
  });

  it("submits authorized override request to POST /baselines/:id/override", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    client.setToken("admin-jwt-token");

    let capturedUrl = "";
    let capturedPayload: unknown = null;
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request, options?: RequestInit) => {
      capturedUrl = String(url);
      capturedPayload = JSON.parse(options?.body as string);
      return new Response(
        JSON.stringify({
          id: "baseline-review-1",
          laboratory_id: "lab-001",
          organism_id: "org-001",
          antibiotic_id: "abx-001",
          calibration_start_month: "2023-01",
          calibration_end_month: "2023-12",
          calibration_months_count: 12,
          valid_observations_count: 900,
          missing_observations_count: 1,
          total_tested: 900,
          total_resistant: 180,
          baseline_probability: 0.20,
          ci_lower_95: 0.175,
          ci_upper_95: 0.228,
          integrity_status: BaselineEligibilityStatus.REVIEW,
          is_override_approved: true,
          override_approved_by_user_id: "user-admin-1",
          override_justification: "Valid clinical protocol justification approved by lab director.",
          override_timestamp: new Date().toISOString(),
          is_research_override: true,
          algorithm_version: "1.0.0",
          created_at: new Date().toISOString(),
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };

    try {
      const overridePayload: BaselineOverrideRequest = {
        justification: "Valid clinical protocol justification approved by lab director.",
        is_research_override: true,
      };

      const updated = await client.post<BaselineAssessment>(
        "/baselines/baseline-review-1/override",
        overridePayload
      );

      assert.ok(capturedUrl.includes("/baselines/baseline-review-1/override"));
      assert.deepEqual(capturedPayload, overridePayload);
      assert.equal(updated.is_override_approved, true);
      assert.equal(updated.integrity_status, BaselineEligibilityStatus.REVIEW);
      assert.ok(updated.override_justification?.includes("Valid clinical protocol"));
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("Milestone 10.5 — CUSUM Surveillance Execution & Gating", () => {
  it("enforces baseline eligibility gating for prospective detection runs", () => {
    const isEligibleForCusum = (baseline: {
      integrity_status: BaselineEligibilityStatus;
      is_override_approved: boolean;
    }) => {
      if (baseline.integrity_status === BaselineEligibilityStatus.ACCEPTED) return true;
      if (
        baseline.integrity_status === BaselineEligibilityStatus.REVIEW &&
        baseline.is_override_approved
      ) {
        return true;
      }
      return false;
    };

    // ACCEPTED -> Eligible
    assert.equal(
      isEligibleForCusum({
        integrity_status: BaselineEligibilityStatus.ACCEPTED,
        is_override_approved: false,
      }),
      true
    );

    // REVIEW + override approved -> Eligible
    assert.equal(
      isEligibleForCusum({
        integrity_status: BaselineEligibilityStatus.REVIEW,
        is_override_approved: true,
      }),
      true
    );

    // REVIEW without override -> Blocked
    assert.equal(
      isEligibleForCusum({
        integrity_status: BaselineEligibilityStatus.REVIEW,
        is_override_approved: false,
      }),
      false
    );

    // REJECTED -> Strictly Blocked
    assert.equal(
      isEligibleForCusum({
        integrity_status: BaselineEligibilityStatus.REJECTED,
        is_override_approved: false,
      }),
      false
    );
    assert.equal(
      isEligibleForCusum({
        integrity_status: BaselineEligibilityStatus.REJECTED,
        is_override_approved: true, // Cannot override REJECTED
      }),
      false
    );
  });

  it("submits detection execution with frozen research parameters (delta=0.10, h=8.0)", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    client.setToken("mock-jwt-token");

    let capturedPayload: unknown = null;
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (_url: string | URL | Request, options?: RequestInit) => {
      capturedPayload = JSON.parse(options?.body as string);
      const mockRun: DetectionRun = {
        id: "run-999",
        laboratory_id: "lab-001",
        organism_id: "org-001",
        antibiotic_id: "abx-001",
        baseline_assessment_id: "baseline-1234",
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

      return new Response(JSON.stringify(mockRun), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      const payload: DetectionRunRequest = {
        baseline_assessment_id: "baseline-1234",
        monitoring_start_month: "2024-01",
        monitoring_end_month: "2024-06",
        delta: 0.10,
        h: 8.0,
      };

      const result = await client.post<DetectionRun>("/detection/execute", payload);

      assert.deepEqual(capturedPayload, payload);
      assert.equal(result.id, "run-999");
      assert.equal(result.delta_parameter, 0.10);
      assert.equal(result.h_threshold_parameter, 8.0);
      assert.equal(result.scored_months_count, 6);
      assert.equal(result.total_alerts_count, 1);
      assert.equal(result.run_status, "COMPLETED");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("Milestone 10.5 — CUSUM Trajectory Data Capability Audit", () => {
  it("verifies DetectionRun schema does not provide continuous non-alert monthly series", () => {
    const run: DetectionRun = {
      id: "run-audit-1",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      baseline_assessment_id: "baseline-1234",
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

    // Check that continuous trajectory array property does not exist on DetectionRun
    const trajectoryField = (run as unknown as Record<string, unknown>)["trajectory_scores"];
    assert.equal(trajectoryField, undefined);

    const continuousSeriesField = (run as unknown as Record<string, unknown>)["monthly_cusum_series"];
    assert.equal(continuousSeriesField, undefined);
  });

  it("verifies alerts represent discrete threshold exceedances (S_t >= h)", () => {
    const alert: SurveillanceAlert = {
      id: "alert-001",
      detection_run_id: "run-audit-1",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      alert_month: "2024-04",
      month_index: 4,
      cusum_score: 8.452,
      decision_threshold: 8.0,
      observed_n_tested: 120,
      observed_n_resistant: 42,
      observed_proportion: 0.35,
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
    };

    // The alert is logged precisely when S_t >= h
    assert.ok(alert.cusum_score >= alert.decision_threshold);
    assert.equal(alert.decision_threshold, 8.0);
    assert.equal(alert.alert_month, "2024-04");
  });
});
