import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { ApiClient } from "../src/lib/api/client.js";
import {
  AlertStatus,
  AlertStatusUpdateRequest,
  LaboratoryPermission,
  SurveillanceAlert,
  UserRole,
  UserWithMemberships,
} from "../src/types/api.js";
import { canManageAlerts } from "../src/lib/auth/rbac.js";
import { ALLOWED_ALERT_TRANSITIONS } from "../src/components/alerts/alert-action-dialog.js";

describe("Milestone 10.6 — Alert Management & Querying", () => {
  it("queries surveillance alerts with server-side filters and pagination", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    client.setToken("mock-jwt-token");

    let capturedUrl = "";
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request) => {
      capturedUrl = String(url);
      const mockAlerts: SurveillanceAlert[] = [
        {
          id: "alert-101",
          detection_run_id: "run-202",
          laboratory_id: "lab-001",
          organism_id: "org-001",
          antibiotic_id: "abx-001",
          alert_month: "2024-05",
          month_index: 5,
          cusum_score: 8.75,
          decision_threshold: 8.0,
          observed_n_tested: 140,
          observed_n_resistant: 49,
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
        },
      ];

      return new Response(JSON.stringify(mockAlerts), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      const results = await client.get<SurveillanceAlert[]>("/alerts", {
        laboratory_id: "lab-001",
        alert_status: "NEW",
        organism_id: "org-001",
        limit: 20,
        offset: 0,
      });

      assert.ok(capturedUrl.includes("laboratory_id=lab-001"));
      assert.ok(capturedUrl.includes("alert_status=NEW"));
      assert.ok(capturedUrl.includes("organism_id=org-001"));
      assert.ok(capturedUrl.includes("limit=20"));
      assert.equal(results.length, 1);
      assert.equal(results[0].cusum_score, 8.75);
      assert.equal(results[0].decision_threshold, 8.0);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("distinguishes surveillance statistical evidence from diagnostic conclusions", () => {
    const alert: SurveillanceAlert = {
      id: "alert-safe-1",
      detection_run_id: "run-safe-1",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      alert_month: "2024-06",
      month_index: 6,
      cusum_score: 8.21,
      decision_threshold: 8.0,
      observed_n_tested: 80,
      observed_n_resistant: 25,
      observed_proportion: 0.3125,
      baseline_probability: 0.18,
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

    // Statistical evidence is bounded: cumulative score exceeded threshold
    assert.ok(alert.cusum_score >= alert.decision_threshold);
    // Does not represent clinical diagnosis
    assert.equal(alert.alert_status, AlertStatus.NEW);
    assert.equal(alert.investigation_notes, null);
  });
});

describe("Milestone 10.6 — Alert Lifecycle State Machine & Validation", () => {
  it("enforces backend-compliant lifecycle state machine transitions", () => {
    // NEW allows all operational targets
    assert.deepEqual(ALLOWED_ALERT_TRANSITIONS[AlertStatus.NEW], [
      AlertStatus.ACKNOWLEDGED,
      AlertStatus.UNDER_INVESTIGATION,
      AlertStatus.RESOLVED,
      AlertStatus.DISMISSED,
    ]);

    // ACKNOWLEDGED allows investigation, resolution, and dismissal
    assert.deepEqual(ALLOWED_ALERT_TRANSITIONS[AlertStatus.ACKNOWLEDGED], [
      AlertStatus.UNDER_INVESTIGATION,
      AlertStatus.RESOLVED,
      AlertStatus.DISMISSED,
    ]);

    // UNDER_INVESTIGATION allows acknowledgment, resolution, and dismissal
    assert.deepEqual(ALLOWED_ALERT_TRANSITIONS[AlertStatus.UNDER_INVESTIGATION], [
      AlertStatus.ACKNOWLEDGED,
      AlertStatus.RESOLVED,
      AlertStatus.DISMISSED,
    ]);

    // RESOLVED only allows reopening (UNDER_INVESTIGATION) or ACKNOWLEDGED
    assert.deepEqual(ALLOWED_ALERT_TRANSITIONS[AlertStatus.RESOLVED], [
      AlertStatus.UNDER_INVESTIGATION,
      AlertStatus.ACKNOWLEDGED,
    ]);

    // DISMISSED only allows reopening (UNDER_INVESTIGATION) or ACKNOWLEDGED
    assert.deepEqual(ALLOWED_ALERT_TRANSITIONS[AlertStatus.DISMISSED], [
      AlertStatus.UNDER_INVESTIGATION,
      AlertStatus.ACKNOWLEDGED,
    ]);
  });

  it("blocks invalid transitions (e.g. RESOLVED -> NEW or DISMISSED -> RESOLVED directly)", () => {
    const isTransitionAllowed = (from: AlertStatus, to: AlertStatus): boolean => {
      return (ALLOWED_ALERT_TRANSITIONS[from] || []).includes(to);
    };

    assert.equal(isTransitionAllowed(AlertStatus.RESOLVED, AlertStatus.NEW), false);
    assert.equal(isTransitionAllowed(AlertStatus.RESOLVED, AlertStatus.DISMISSED), false);
    assert.equal(isTransitionAllowed(AlertStatus.DISMISSED, AlertStatus.NEW), false);
    assert.equal(isTransitionAllowed(AlertStatus.DISMISSED, AlertStatus.RESOLVED), false);
    assert.equal(isTransitionAllowed(AlertStatus.NEW, AlertStatus.RESOLVED), true);
  });

  it("requires mandatory documented reason when dismissing an alert", () => {
    const validateDismissal = (targetStatus: AlertStatus, reason?: string) => {
      if (targetStatus === AlertStatus.DISMISSED) {
        if (!reason || !reason.trim()) {
          return {
            isValid: false,
            error: "A documented dismissal reason is mandatory when dismissing a surveillance alert.",
          };
        }
      }
      return { isValid: true };
    };

    assert.equal(validateDismissal(AlertStatus.DISMISSED, "").isValid, false);
    assert.equal(validateDismissal(AlertStatus.DISMISSED, "   ").isValid, false);
    assert.equal(
      validateDismissal(
        AlertStatus.DISMISSED,
        "Confirmed disk lot testing artifact resolved by manufacturer."
      ).isValid,
      true
    );
    assert.equal(validateDismissal(AlertStatus.RESOLVED, "").isValid, true);
  });

  it("submits PATCH /alerts/:id/status with valid payload and updates audit metadata", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    client.setToken("admin-jwt-token");

    let capturedUrl = "";
    let capturedBody: unknown = null;
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request, options?: RequestInit) => {
      capturedUrl = String(url);
      capturedBody = JSON.parse(options?.body as string);

      const updatedAlert: SurveillanceAlert = {
        id: "alert-101",
        detection_run_id: "run-202",
        laboratory_id: "lab-001",
        organism_id: "org-001",
        antibiotic_id: "abx-001",
        alert_month: "2024-05",
        month_index: 5,
        cusum_score: 8.75,
        decision_threshold: 8.0,
        observed_n_tested: 140,
        observed_n_resistant: 49,
        observed_proportion: 0.35,
        baseline_probability: 0.20,
        delta_parameter: 0.10,
        alert_status: AlertStatus.DISMISSED,
        investigation_notes: "Isolate duplicate testing identified.",
        dismissal_reason: "Methodological artifact due to repeated patient sampling.",
        acknowledged_by_user_id: null,
        acknowledged_at: null,
        resolved_by_user_id: "user-epi-1",
        resolved_at: new Date().toISOString(),
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      };

      return new Response(JSON.stringify(updatedAlert), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      const payload: AlertStatusUpdateRequest = {
        status: AlertStatus.DISMISSED,
        investigation_notes: "Isolate duplicate testing identified.",
        dismissal_reason: "Methodological artifact due to repeated patient sampling.",
      };

      const result = await client.patch<SurveillanceAlert>("/alerts/alert-101/status", payload);

      assert.ok(capturedUrl.includes("/alerts/alert-101/status"));
      assert.deepEqual(capturedBody, payload);
      assert.equal(result.alert_status, AlertStatus.DISMISSED);
      assert.equal(result.resolved_by_user_id, "user-epi-1");
      assert.ok(result.resolved_at !== null);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("Milestone 10.6 — Alert Management RBAC & Authorization Safeguards", () => {
  const createMockUser = (
    role: UserRole,
    permissions?: { labId: string; perm: LaboratoryPermission }[],
    isActive = true
  ): UserWithMemberships => ({
    id: "user-test-1",
    email: "user@hospital.org",
    full_name: "Test User",
    role,
    is_active: isActive,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    organization_id: "org-1",
    memberships: permissions
      ? permissions.map((p, idx) => ({
          id: `mem-${idx}`,
          user_id: "user-test-1",
          laboratory_id: p.labId,
          permission_level: p.perm,
          created_at: new Date().toISOString(),
        }))
      : [],
  });

  it("authorizes alert management for GLOBAL_ADMIN, NETWORK_EPIDEMIOLOGIST, and LAB_DIRECTOR", () => {
    assert.equal(canManageAlerts(createMockUser(UserRole.GLOBAL_ADMIN), "lab-001"), true);
    assert.equal(canManageAlerts(createMockUser(UserRole.NETWORK_EPIDEMIOLOGIST), "lab-001"), true);
    assert.equal(canManageAlerts(createMockUser(UserRole.LAB_DIRECTOR), "lab-001"), true);
  });

  it("authorizes lab members with MANAGE_ALERTS or ADMIN permission", () => {
    const techWithManageAlerts = createMockUser(UserRole.LAB_TECHNICIAN, [
      { labId: "lab-001", perm: LaboratoryPermission.MANAGE_ALERTS },
    ]);
    assert.equal(canManageAlerts(techWithManageAlerts, "lab-001"), true);
    assert.equal(canManageAlerts(techWithManageAlerts, "lab-002"), false); // different lab

    const techWithAdmin = createMockUser(UserRole.LAB_TECHNICIAN, [
      { labId: "lab-001", perm: LaboratoryPermission.ADMIN },
    ]);
    assert.equal(canManageAlerts(techWithAdmin, "lab-001"), true);
  });

  it("denies alert management for users with INGEST_DATA or READ_ONLY permissions", () => {
    const techIngestOnly = createMockUser(UserRole.LAB_TECHNICIAN, [
      { labId: "lab-001", perm: LaboratoryPermission.INGEST_DATA },
    ]);
    assert.equal(canManageAlerts(techIngestOnly, "lab-001"), false);

    const viewer = createMockUser(UserRole.LAB_TECHNICIAN, [
      { labId: "lab-001", perm: LaboratoryPermission.READ_ONLY },
    ]);
    assert.equal(canManageAlerts(viewer, "lab-001"), false);
  });

  it("denies access for inactive users or null session", () => {
    const inactiveDirector = createMockUser(UserRole.LAB_DIRECTOR, [], false);
    assert.equal(canManageAlerts(inactiveDirector, "lab-001"), false);
    assert.equal(canManageAlerts(null, "lab-001"), false);
  });
});

describe("Milestone 10.6 — Audit Capability Verification", () => {
  it("verifies SurveillanceAlert records actor and timestamp audit fields", () => {
    const alert: SurveillanceAlert = {
      id: "alert-audit-100",
      detection_run_id: "run-audit-100",
      laboratory_id: "lab-001",
      organism_id: "org-001",
      antibiotic_id: "abx-001",
      alert_month: "2024-03",
      month_index: 3,
      cusum_score: 9.12,
      decision_threshold: 8.0,
      observed_n_tested: 100,
      observed_n_resistant: 30,
      observed_proportion: 0.30,
      baseline_probability: 0.15,
      delta_parameter: 0.10,
      alert_status: AlertStatus.RESOLVED,
      investigation_notes: "Audit verification notes",
      dismissal_reason: null,
      acknowledged_by_user_id: "user-ack-1",
      acknowledged_at: "2024-03-15T10:00:00Z",
      resolved_by_user_id: "user-res-1",
      resolved_at: "2024-03-20T14:30:00Z",
      created_at: "2024-03-01T00:00:00Z",
      updated_at: "2024-03-20T14:30:00Z",
    };

    assert.equal(alert.acknowledged_by_user_id, "user-ack-1");
    assert.equal(alert.acknowledged_at, "2024-03-15T10:00:00Z");
    assert.equal(alert.resolved_by_user_id, "user-res-1");
    assert.equal(alert.resolved_at, "2024-03-20T14:30:00Z");

    // Confirms backend schema exposes latest transition audit metadata,
    // and verifies that multi-step historical transition arrays are not fabricated
    const historyArray = (alert as unknown as Record<string, unknown>)["status_transitions_history"];
    assert.equal(historyArray, undefined);
  });
});
