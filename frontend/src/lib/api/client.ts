import { APIErrorResponse } from "@/types/api";

export class ApiError extends Error {
  public status: number;
  public detail: string | unknown;
  public raw: unknown;

  constructor(status: number, message: string, detail?: string | unknown, raw?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail ?? message;
    this.raw = raw;
  }
}

export type TokenProvider = () => string | null;
export type UnauthorizedHandler = () => void;

export class ApiClient {
  private baseUrl: string;
  private tokenProvider: TokenProvider | null = null;
  private token: string | null = null;
  private onUnauthorizedHandler: UnauthorizedHandler | null = null;

  constructor(baseUrl?: string) {
    const defaultBaseUrl =
      process.env.NODE_ENV === "production" ? "/api/v1" : "http://localhost:8000/api/v1";
    this.baseUrl = (baseUrl || process.env.NEXT_PUBLIC_API_BASE_URL || defaultBaseUrl).replace(/\/$/, "");
  }

  public getBaseUrl(): string {
    return this.baseUrl;
  }

  public setToken(token: string | null) {
    this.token = token;
  }

  public getToken(): string | null {
    if (this.token) {
      return this.token;
    }
    if (this.tokenProvider) {
      return this.tokenProvider();
    }
    if (typeof window !== "undefined") {
      return localStorage.getItem("amr_access_token");
    }
    return null;
  }

  public setTokenProvider(provider: TokenProvider) {
    this.tokenProvider = provider;
  }

  public setOnUnauthorized(handler: UnauthorizedHandler) {
    this.onUnauthorizedHandler = handler;
  }

  private getHeaders(customHeaders: Record<string, string> = {}, isJson = true): HeadersInit {
    const headers: Record<string, string> = {
      ...customHeaders,
    };

    if (isJson && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    const token = this.getToken();
    if (token && !headers["Authorization"]) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    return headers;
  }

  private async handleResponse<T>(response: Response): Promise<T> {
    if (response.status === 204) {
      return {} as T;
    }

    let data: unknown;
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
      try {
        data = await response.json();
      } catch {
        data = null;
      }
    } else {
      try {
        data = await response.text();
      } catch {
        data = null;
      }
    }

    if (!response.ok) {
      // If 401 Unauthorized, notify registered session handler
      if (response.status === 401 && this.onUnauthorizedHandler) {
        this.onUnauthorizedHandler();
      }

      let message = `Request failed with status ${response.status}`;
      let detail: string | unknown = message;

      if (data && typeof data === "object") {
        const errorResp = data as APIErrorResponse;
        if (typeof errorResp.detail === "string") {
          message = errorResp.detail;
          detail = errorResp.detail;
        } else if (errorResp.detail) {
          detail = errorResp.detail;
          message = JSON.stringify(errorResp.detail);
        }
      } else if (typeof data === "string" && data.trim().length > 0) {
        message = data;
        detail = data;
      }

      throw new ApiError(response.status, message, detail, data);
    }

    return data as T;
  }

  public async get<T>(path: string, params?: Record<string, unknown>, headers?: Record<string, string>): Promise<T> {
    let url = `${this.baseUrl}${path.startsWith("/") ? path : `/${path}`}`;
    if (params) {
      const queryParams = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          queryParams.append(key, String(value));
        }
      });
      const qs = queryParams.toString();
      if (qs) {
        url += (url.includes("?") ? "&" : "?") + qs;
      }
    }

    const response = await fetch(url, {
      method: "GET",
      headers: this.getHeaders(headers, true),
    });

    return this.handleResponse<T>(response);
  }

  public async post<T>(path: string, body?: unknown, headers?: Record<string, string>): Promise<T> {
    const url = `${this.baseUrl}${path.startsWith("/") ? path : `/${path}`}`;
    const response = await fetch(url, {
      method: "POST",
      headers: this.getHeaders(headers, true),
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });

    return this.handleResponse<T>(response);
  }

  public async patch<T>(path: string, body?: unknown, headers?: Record<string, string>): Promise<T> {
    const url = `${this.baseUrl}${path.startsWith("/") ? path : `/${path}`}`;
    const response = await fetch(url, {
      method: "PATCH",
      headers: this.getHeaders(headers, true),
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });

    return this.handleResponse<T>(response);
  }

  public async delete<T>(path: string, headers?: Record<string, string>): Promise<T> {
    const url = `${this.baseUrl}${path.startsWith("/") ? path : `/${path}`}`;
    const response = await fetch(url, {
      method: "DELETE",
      headers: this.getHeaders(headers, true),
    });

    return this.handleResponse<T>(response);
  }

  public async upload<T>(path: string, formData: FormData, headers?: Record<string, string>): Promise<T> {
    const url = `${this.baseUrl}${path.startsWith("/") ? path : `/${path}`}`;
    const response = await fetch(url, {
      method: "POST",
      headers: this.getHeaders(headers, false), // Browser automatically sets Content-Type with boundary for FormData
      body: formData,
    });

    return this.handleResponse<T>(response);
  }
}

export const apiClient = new ApiClient();
