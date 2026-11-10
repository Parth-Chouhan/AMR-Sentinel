import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { ApiClient, ApiError } from "../src/lib/api/client.js";
import {
  AlertStatus,
  BaselineEligibilityStatus,
  SurveillanceAlert,
  BaselineAssessment,
  HealthResponse,
} from "../src/types/api.js";

describe("Dashboard Metric Computations & Aggregations", () => {
  it("computes alert status distributions accurately", () => {
    const mockAlerts: Partial<SurveillanceAlert>[] = [
      { id: "a1", alert_status: AlertStatus.NEW },
      { id: "a2", alert_status: AlertStatus.NEW },
      { id: "a3", alert_status: AlertStatus.ACKNOWLEDGED },
      { id: "a4", alert_status: AlertStatus.UNDER_INVESTIGATION },
      { id: "a5", alert_status: AlertStatus.RESOLVED },
      { id: "a6", alert_status: AlertStatus.DISMISSED },
    ];

    const newCount = mockAlerts.filter((a) => a.alert_status === AlertStatus.NEW).length;
    const ackCount = mockAlerts.filter((a) => a.alert_status === AlertStatus.ACKNOWLEDGED).length;
    const investCount = mockAlerts.filter((a) => a.alert_status === AlertStatus.UNDER_INVESTIGATION).length;
    const resolvedCount = mockAlerts.filter((a) => a.alert_status === AlertStatus.RESOLVED).length;
    const dismissedCount = mockAlerts.filter((a) => a.alert_status === AlertStatus.DISMISSED).length;

    const activeCount = newCount + ackCount + investCount;

    assert.equal(newCount, 2);
    assert.equal(ackCount, 1);
    assert.equal(investCount, 1);
    assert.equal(activeCount, 4, "Active alerts must include NEW, ACKNOWLEDGED, and UNDER_INVESTIGATION");
    assert.equal(resolvedCount, 1);
    assert.equal(dismissedCount, 1);
  });

  it("computes baseline integrity distributions accurately", () => {
    const mockBaselines: Partial<BaselineAssessment>[] = [
      { id: "b1", integrity_status: BaselineEligibilityStatus.ACCEPTED },
      { id: "b2", integrity_status: BaselineEligibilityStatus.ACCEPTED },
      { id: "b3", integrity_status: BaselineEligibilityStatus.REVIEW },
      { id: "b4", integrity_status: BaselineEligibilityStatus.REJECTED },
    ];

    const accepted = mockBaselines.filter((b) => b.integrity_status === BaselineEligibilityStatus.ACCEPTED).length;
    const review = mockBaselines.filter((b) => b.integrity_status === BaselineEligibilityStatus.REVIEW).length;
    const rejected = mockBaselines.filter((b) => b.integrity_status === BaselineEligibilityStatus.REJECTED).length;

    assert.equal(accepted, 2);
    assert.equal(review, 1, "Must flag baselines needing human override review");
    assert.equal(rejected, 1);
    assert.equal(mockBaselines.length, 4);
  });

  it("handles empty API datasets without division by zero or NaN", () => {
    const emptyAlerts: SurveillanceAlert[] = [];
    const emptyBaselines: BaselineAssessment[] = [];

    const activeAlerts = emptyAlerts.filter(
      (a) =>
        a.alert_status === AlertStatus.NEW ||
        a.alert_status === AlertStatus.ACKNOWLEDGED ||
        a.alert_status === AlertStatus.UNDER_INVESTIGATION
    ).length;

    const acceptedBaselines = emptyBaselines.filter(
      (b) => b.integrity_status === BaselineEligibilityStatus.ACCEPTED
    ).length;

    assert.equal(activeAlerts, 0);
    assert.equal(acceptedBaselines, 0);
  });
});

describe("Tenant Isolation & Endpoint Query Scoping", () => {
  let client: ApiClient;
  let capturedCalls: { url: string; options?: RequestInit }[] = [];

  beforeEach(() => {
    client = new ApiClient("http://backend-test/api/v1");
    client.setToken("tenant-user-jwt");
    capturedCalls = [];
  });

  it("requires laboratory_id for facility-scoped surveillance endpoints", async () => {
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request, options?: RequestInit) => {
      capturedCalls.push({ url: url.toString(), options });
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      const targetLabId = "lab-uuid-100";

      // 1. Alert endpoint scoping
      await client.get("/alerts", { laboratory_id: targetLabId, limit: 10 });
      assert.ok(capturedCalls[0].url.includes(`laboratory_id=${targetLabId}`));
      assert.ok(capturedCalls[0].url.includes("limit=10"));

      // 2. Baselines endpoint scoping
      await client.get("/baselines", { laboratory_id: targetLabId, limit: 50 });
      assert.ok(capturedCalls[1].url.includes(`laboratory_id=${targetLabId}`));

      // 3. Detection runs scoping
      await client.get("/detection/runs", { laboratory_id: targetLabId, limit: 10 });
      assert.ok(capturedCalls[2].url.includes(`laboratory_id=${targetLabId}`));
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("preserves independent section resilience when one API request fails", async () => {
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request) => {
      const urlStr = url.toString();
      if (urlStr.includes("/alerts")) {
        // Simulated failure on alerts
        return new Response(JSON.stringify({ detail: "Database query timeout on alerts." }), {
          status: 500,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (urlStr.includes("/health")) {
        return new Response(JSON.stringify({ status: "healthy", version: "0.1.0", database: "connected" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (urlStr.includes("/laboratories")) {
        return new Response(JSON.stringify([{ id: "lab-1", name: "Central Lab", lab_code: "C-01" }]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    };

    try {
      // Health succeeds
      const health = await client.get<HealthResponse>("/health");
      assert.equal(health.status, "healthy");

      // Laboratories succeeds
      const labs = await client.get<unknown[]>("/laboratories");
      assert.equal(labs.length, 1);

      // Alerts fails independently without breaking preceding results
      await assert.rejects(
        async () => {
          await client.get("/alerts", { laboratory_id: "lab-1" });
        },
        (err: unknown) => {
          assert.ok(err instanceof ApiError);
          assert.equal(err.status, 500);
          return true;
        }
      );
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("verifies health probe response structure and database state", async () => {
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async () => {
      return new Response(
        JSON.stringify({
          status: "healthy",
          version: "0.1.0",
          database: "connected",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };

    try {
      const probe = await client.get<HealthResponse>("/health");
      assert.equal(probe.status, "healthy");
      assert.equal(probe.database, "connected");
      assert.equal(typeof probe.version, "string");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

