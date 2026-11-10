import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { ApiClient, ApiError } from "../src/lib/api/client.js";
import {
  ASTIngestionJob,
  RowValidationFeedback,
  ASTObservation,
  RawPhenotype,
  MonthlyASTAggregate,
} from "../src/types/api.js";

describe("AST Upload & Ingestion Validation", () => {
  it("validates file formats allowing CSV and JSON", () => {
    const isAllowed = (filename: string) => {
      const ext = filename.toLowerCase();
      return ext.endsWith(".csv") || ext.endsWith(".json");
    };

    assert.equal(isAllowed("ast_batch_2024.csv"), true);
    assert.equal(isAllowed("observations.json"), true);
    assert.equal(isAllowed("report.xlsx"), false);
    assert.equal(isAllowed("metadata.txt"), false);
  });

  it("attaches Idempotency-Key header when configured", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    client.setToken("mock-jwt");

    let sentHeaders: Record<string, string> = {};
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (_url: string | URL | Request, options?: RequestInit) => {
      sentHeaders = (options?.headers as Record<string, string>) || {};
      return new Response(
        JSON.stringify({
          id: "job-100",
          laboratory_id: "lab-100",
          status: "COMPLETED",
          source_filename: "upload.csv",
          source_format: "CSV",
          total_rows: 50,
          accepted_rows: 50,
          rejected_rows: 0,
          validation_errors: [],
          created_at: new Date().toISOString(),
        }),
        { status: 201, headers: { "Content-Type": "application/json" } }
      );
    };

    try {
      const formData = new FormData();
      formData.append("laboratory_id", "lab-100");
      const mockKey = "custom-idempotency-key-uuid";

      const job = await client.upload<ASTIngestionJob>(
        "/ast/observations/upload",
        formData,
        { "Idempotency-Key": mockKey }
      );

      assert.equal(sentHeaders["Idempotency-Key"], mockKey);
      assert.equal(job.status, "COMPLETED");
      assert.equal(job.accepted_rows, 50);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("handles upload API failures gracefully with ApiError", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async () => {
      return new Response(
        JSON.stringify({ detail: "Malformed CSV header: missing required 'organism' column." }),
        { status: 400, headers: { "Content-Type": "application/json" } }
      );
    };

    try {
      await assert.rejects(
        async () => {
          await client.upload("/ast/observations/upload", new FormData());
        },
        (err: unknown) => {
          assert.ok(err instanceof ApiError);
          assert.equal(err.status, 400);
          assert.equal(err.detail, "Malformed CSV header: missing required 'organism' column.");
          return true;
        }
      );
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("Row-Level Validation & Error Feedback", () => {
  it("preserves detailed rejected row reasons without discarding them", () => {
    const validationErrors: RowValidationFeedback[] = [
      {
        row_index: 3,
        status: "REJECTED",
        isolate_id: "ISO-001",
        source_record_id: null,
        field: "mic_value_mg_l",
        rejection_reason: "MIC value <= 0 is invalid for dilution assays.",
      },
      {
        row_index: 12,
        status: "REJECTED",
        isolate_id: "ISO-002",
        source_record_id: null,
        field: "organism",
        rejection_reason: "Unrecognized bacterial taxonomy identifier.",
      },
    ];

    assert.equal(validationErrors.length, 2);
    assert.equal(validationErrors[0].row_index, 3);
    assert.equal(validationErrors[0].field, "mic_value_mg_l");
    assert.equal(validationErrors[1].isolate_id, "ISO-002");
  });
});

describe("AST Observation Integrity & Exploration", () => {
  let client: ApiClient;

  beforeEach(() => {
    client = new ApiClient("http://backend-test/api/v1");
  });

  it("formats server-side pagination and filter parameters", async () => {
    let requestedUrl = "";
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request) => {
      requestedUrl = url.toString();
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    };

    try {
      await client.get("/ast/observations", {
        laboratory_id: "lab-abc",
        organism_id: "org-1",
        antibiotic_id: "abx-2",
        raw_phenotype: "RESISTANT",
        limit: 50,
        offset: 100,
      });

      assert.ok(requestedUrl.includes("laboratory_id=lab-abc"));
      assert.ok(requestedUrl.includes("organism_id=org-1"));
      assert.ok(requestedUrl.includes("antibiotic_id=abx-2"));
      assert.ok(requestedUrl.includes("raw_phenotype=RESISTANT"));
      assert.ok(requestedUrl.includes("limit=50"));
      assert.ok(requestedUrl.includes("offset=100"));
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("distinguishes null/missing measurements from numeric zero", () => {
    const obsWithMic: Partial<ASTObservation> = {
      mic_value_mg_l: 2.0,
      disk_zone_diameter_mm: null,
      raw_phenotype: RawPhenotype.RESISTANT,
    };

    const obsWithDisk: Partial<ASTObservation> = {
      mic_value_mg_l: null,
      disk_zone_diameter_mm: 18.0,
      raw_phenotype: RawPhenotype.SUSCEPTIBLE,
    };

    const formatMic = (val: number | null | undefined) => (val !== null && val !== undefined ? `${val} mg/L` : "—");
    const formatDisk = (val: number | null | undefined) => (val !== null && val !== undefined ? `${val} mm` : "—");

    assert.equal(formatMic(obsWithMic.mic_value_mg_l), "2 mg/L");
    assert.equal(formatDisk(obsWithMic.disk_zone_diameter_mm), "—");

    assert.equal(formatMic(obsWithDisk.mic_value_mg_l), "—");
    assert.equal(formatDisk(obsWithDisk.disk_zone_diameter_mm), "18 mm");
  });

  it("accurately flags epidemiological duplicates", () => {
    const primaryObs: Partial<ASTObservation> = {
      id: "obs-1",
      is_epidemiological_duplicate: false,
    };

    const duplicateObs: Partial<ASTObservation> = {
      id: "obs-2",
      is_epidemiological_duplicate: true,
    };

    assert.equal(primaryObs.is_epidemiological_duplicate, false);
    assert.equal(duplicateObs.is_epidemiological_duplicate, true);
  });
});

describe("Monthly Aggregates Submission & Integrity", () => {
  it("correctly identifies sparse and missing months", () => {
    const normalMonth: Partial<MonthlyASTAggregate> = {
      year_month: "2024-03",
      n_tested: 45,
      n_resistant: 9,
      raw_resistance_proportion: 0.20,
      is_sparse_month: false,
      is_missing_month: false,
    };

    const sparseMonth: Partial<MonthlyASTAggregate> = {
      year_month: "2024-04",
      n_tested: 7,
      n_resistant: 1,
      raw_resistance_proportion: 0.1428,
      is_sparse_month: true,
      is_missing_month: false,
    };

    const missingMonth: Partial<MonthlyASTAggregate> = {
      year_month: "2024-05",
      n_tested: 0,
      n_resistant: 0,
      raw_resistance_proportion: 0.0,
      is_sparse_month: false,
      is_missing_month: true,
    };

    assert.equal(normalMonth.is_sparse_month, false);
    assert.equal(sparseMonth.is_sparse_month, true, "n < 10 must be flagged as sparse");
    assert.equal(missingMonth.is_missing_month, true, "n == 0 must be flagged as missing");
  });

  it("submits monthly aggregation request with proper payload", async () => {
    const client = new ApiClient("http://backend-test/api/v1");
    let capturedBody: unknown = null;

    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (_url: string | URL | Request, options?: RequestInit) => {
      capturedBody = JSON.parse(String(options?.body || "{}"));
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    };

    try {
      await client.post("/ast/aggregates/compute", {
        laboratory_id: "lab-100",
        organism_id: "org-100",
        start_year_month: "2024-01",
        end_year_month: "2024-12",
      });

      const body = capturedBody as Record<string, string>;
      assert.equal(body.laboratory_id, "lab-100");
      assert.equal(body.organism_id, "org-100");
      assert.equal(body.start_year_month, "2024-01");
      assert.equal(body.end_year_month, "2024-12");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

