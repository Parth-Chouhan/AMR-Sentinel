import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { decodeJwtPayload, isTokenExpired } from "../src/lib/auth/jwt.js";
import { ApiClient, ApiError } from "../src/lib/api/client.js";

function createMockJwt(claims: Record<string, unknown>): string {
  const header = Buffer.from(JSON.stringify({ alg: "HS256", typ: "JWT" })).toString("base64url");
  const payload = Buffer.from(JSON.stringify(claims)).toString("base64url");
  const signature = "mock_signature";
  return `${header}.${payload}.${signature}`;
}

describe("JWT Utilities", () => {
  it("decodes a valid JWT token payload", () => {
    const claims = {
      sub: "123e4567-e89b-12d3-a456-426614174000",
      org_id: "org-1234",
      role: "LAB_DIRECTOR",
      exp: 1893456000, // Year 2030
    };
    const token = createMockJwt(claims);
    const decoded = decodeJwtPayload(token);

    assert.ok(decoded);
    assert.equal(decoded.sub, claims.sub);
    assert.equal(decoded.org_id, claims.org_id);
    assert.equal(decoded.role, claims.role);
    assert.equal(decoded.exp, claims.exp);
  });

  it("returns null for malformed tokens", () => {
    assert.equal(decodeJwtPayload(""), null);
    assert.equal(decodeJwtPayload("not-a-jwt"), null);
    assert.equal(decodeJwtPayload("a.b"), null);
  });

  it("detects expired tokens correctly", () => {
    const expiredClaims = {
      sub: "user-1",
      exp: Math.floor(Date.now() / 1000) - 3600, // 1 hour ago
    };
    const expiredToken = createMockJwt(expiredClaims);
    assert.equal(isTokenExpired(expiredToken), true);
  });

  it("detects valid active tokens correctly", () => {
    const validClaims = {
      sub: "user-1",
      exp: Math.floor(Date.now() / 1000) + 3600, // 1 hour in future
    };
    const validToken = createMockJwt(validClaims);
    assert.equal(isTokenExpired(validToken), false);
  });

  it("evaluates buffer window before actual expiration", () => {
    const nearExpiryClaims = {
      sub: "user-1",
      exp: Math.floor(Date.now() / 1000) + 5, // 5 seconds from now
    };
    const nearExpiryToken = createMockJwt(nearExpiryClaims);
    // With 15s buffer, 5s remaining should be treated as expired
    assert.equal(isTokenExpired(nearExpiryToken, 15), true);
    // With 2s buffer, 5s remaining is still considered active
    assert.equal(isTokenExpired(nearExpiryToken, 2), false);
  });

  it("treats null or empty token as expired", () => {
    assert.equal(isTokenExpired(null), true);
    assert.equal(isTokenExpired(""), true);
  });
});

describe("ApiClient Authentication & Session Lifecycle", () => {
  let client: ApiClient;
  let mockFetchCalls: { url: string; options?: RequestInit }[] = [];

  beforeEach(() => {
    client = new ApiClient("http://test-api/api/v1");
    mockFetchCalls = [];
  });

  it("sets and includes Bearer token in request headers", async () => {
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async (url: string | URL | Request, options?: RequestInit) => {
      mockFetchCalls.push({ url: url.toString(), options });
      return new Response(JSON.stringify({ status: "ok" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      client.setToken("my-secret-access-token");
      await client.get("/health");

      assert.equal(mockFetchCalls.length, 1);
      const headers = mockFetchCalls[0].options?.headers as Record<string, string>;
      assert.equal(headers["Authorization"], "Bearer my-secret-access-token");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("triggers onUnauthorized callback on HTTP 401 response", async () => {
    let unauthorizedTriggered = false;
    client.setOnUnauthorized(() => {
      unauthorizedTriggered = true;
    });

    const originalFetch = globalThis.fetch;
    globalThis.fetch = async () => {
      return new Response(JSON.stringify({ detail: "Invalid token or expired session." }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      await assert.rejects(
        async () => {
          await client.get("/users/me");
        },
        (err: unknown) => {
          assert.ok(err instanceof ApiError);
          assert.equal(err.status, 401);
          assert.equal(err.message, "Invalid token or expired session.");
          return true;
        }
      );

      assert.equal(unauthorizedTriggered, true, "onUnauthorized callback should be invoked");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("handles HTTP 403 Forbidden with proper error detail", async () => {
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async () => {
      return new Response(JSON.stringify({ detail: "Insufficient laboratory privileges." }), {
        status: 403,
        headers: { "Content-Type": "application/json" },
      });
    };

    try {
      await assert.rejects(
        async () => {
          await client.post("/baselines/assessments/test-id/override", { mean: 0.15 });
        },
        (err: unknown) => {
          assert.ok(err instanceof ApiError);
          assert.equal(err.status, 403);
          assert.equal(err.detail, "Insufficient laboratory privileges.");
          return true;
        }
      );
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("handles logout by clearing active token", async () => {
    client.setToken("token-to-clear");
    assert.equal(client.getToken(), "token-to-clear");

    client.setToken(null);
    assert.equal(client.getToken(), null);
  });
});

