# AMR Sentinel — Frontend Authentication & RBAC Architecture
## Milestone 10.2 Architectural Specification & Security Assessment

---

### 1. Context & Architectural Options

AMR Sentinel is an evidence-based antimicrobial resistance surveillance research platform. The backend is a FastAPI modular monolith exposing REST endpoints under `/api/v1/*` secured by JWT Bearer tokens issued via `POST /api/v1/auth/login`.

Two primary client authentication patterns were evaluated for the Next.js frontend:

#### Option A: Direct Browser Bearer-Token Authentication (Selected)
- The frontend client directly requests `POST /api/v1/auth/login` and receives an `access_token` (`Bearer`) along with basic user metadata.
- The active token is stored in memory (`ApiClient` singleton and `AuthContext`), and persisted to browser storage (`localStorage` / `sessionStorage`) for page-reload persistence.
- The token is attached to every subsequent outgoing request via the standard `Authorization: Bearer <token>` header.
- On HTTP 401 or token expiration, the client clears local session storage and triggers immediate redirection to `/login`.

#### Option B: Next.js Server-Side BFF (Backend-For-Frontend) with HTTP-Only Cookies
- Next.js Route Handlers (`/api/auth/login`, `/api/auth/logout`) receive credentials, call FastAPI's `/api/v1/auth/login`, and write the returned access token into an `HttpOnly`, `SameSite=Lax`, `Secure` cookie.
- Every API request from the browser must either:
  1. Proxy through Next.js server-side API routes, which read the cookie and inject the `Authorization: Bearer <token>` header before relaying the request to FastAPI; or
  2. The FastAPI backend must be modified to accept ambient cookies across domains/origins with custom CORS credential handling and anti-CSRF token verification.

---

### 2. Comparative Security Analysis & Trade-Off Matrix

| Security / Operational Dimension | Option A: Direct Browser Bearer | Option B: Next.js Server BFF (Cookies) |
| :--- | :--- | :--- |
| **Token Storage** | In-memory during runtime + browser web storage (`localStorage` / `sessionStorage`). | `HttpOnly`, `SameSite=Lax` cookie in browser. |
| **XSS Exposure** | If arbitrary script execution (XSS) occurs, an attacker can access web storage or in-memory variables. | JavaScript cannot read `HttpOnly` cookie directly, but XSS can still forge requests through the proxy. |
| **CSRF Vulnerability** | **Immune.** Standard Bearer tokens in custom headers (`Authorization: Bearer`) are NOT automatically sent by browsers on cross-origin requests. | **Vulnerable to cross-site request forgery** unless explicit anti-CSRF double-submit cookies or custom headers are verified on every mutating endpoint. |
| **Backend Requirements** | **Zero backend changes required.** Directly matches existing FastAPI OpenAPI contracts. | **Significant backend or infrastructure additions required.** Requires building an entire Next.js reverse-proxy layer for all existing and future API routes (`/api/v1/ast/*`, `/api/v1/monitoring/*`, `/api/v1/alerts/*`, `/api/v1/baselines/*`, etc.) OR rewriting backend FastAPI authentication middleware to support cookies and CORS credentials. |
| **Token Refresh & Revocation** | Backend does **not** issue refresh tokens or maintain a token revocation/blacklist table. Session duration is strictly governed by JWT expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`). | BFF does not solve token revocation or refresh without database-backed session tables on either the backend or Next.js server. |
| **Network & Performance Overhead** | Direct single-hop HTTP requests from browser to FastAPI backend. | Double-hop network latency (Browser &rarr; Next.js Server &rarr; FastAPI Backend &rarr; Next.js Server &rarr; Browser) for every data query and multipart CSV upload. |
| **Logout Semantics** | Instant client-side state wipe (token removed from memory and storage, API client reset, query cache purged). | Requires an explicit route call to clear the cookie, plus cache wipe. |

---

### 3. Recommended Approach & Decision

**Selected: Enhanced Option A (Direct Browser Bearer-Token Authentication)**

#### Rationale:
1. **Compatibility with Existing Monolith**: The FastAPI backend is completely implemented, verified (400 automated tests), and specifically designed for Bearer-token authentication. Building a full Next.js BFF proxy layer adds heavy infrastructure overhead, dual-hop latency (especially detrimental to multi-megabyte AST CSV uploads), and introduces CSRF vulnerabilities without solving server-side token revocation.
2. **Mitigations for Option A**:
   - **XSS Defense**: AMR Sentinel does not render user-generated HTML or arbitrary markdown from unverified sources. React 19 natively escapes rendered strings. Strict Content Security Policy (CSP) headers are enforced.
   - **Proactive Expiration Verification**: Before initiating requests, the client decodes the JWT `exp` timestamp. If expired, it triggers a clean session termination rather than waiting for an unhandled rejection.
   - **Global 401 Interceptor**: The `ApiClient` registers an `onUnauthorized` callback that immediately purges stored state and redirects to `/login?session_expired=1`.
   - **Zero Secret Commits**: No tokens, salts, or passwords are hardcoded or committed.

---

### 4. Role-Based Access Control (RBAC) Specification

The backend models two levels of authorization:
1. **System-Level User Role (`UserRole`)**:
   - `GLOBAL_ADMIN`: Full access across organizations, laboratories, and surveillance configuration.
   - `NETWORK_EPIDEMIOLOGIST`: Cross-laboratory analytical visibility across the entire organization.
   - `LAB_DIRECTOR`: Administrative governance for assigned laboratories; authority to override baselines and resolve alerts.
   - `LAB_TECHNICIAN`: Operational access; authorized to upload AST datasets and view surveillance data.
2. **Laboratory-Level Permission (`LaboratoryPermission`)**:
   - `READ_ONLY`: View AST data, baselines, and alerts.
   - `INGEST_DATA`: Upload and process raw AST observation CSVs.
   - `MANAGE_ALERTS`: Acknowledge, investigate, and resolve surveillance alerts.
   - `ADMIN`: Laboratory administration and user assignment.

#### Frontend RBAC Guarantees:
- Frontend RBAC serves strictly as a **UX guiding layer** (conditionally disabling buttons, hiding privileged routes, displaying role badges).
- The FastAPI backend remains the **sole authoritative boundary** for authorization and data isolation. Every API request is verified server-side against the JWT claims and database state.

