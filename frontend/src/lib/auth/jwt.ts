import { TokenPayload } from "@/types/api";

/**
 * Decode JWT payload safely in browser environments without third-party dependencies.
 */
export function decodeJwtPayload(token: string): TokenPayload | null {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) {
      return null;
    }
    const payloadBase64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const jsonPayload = decodeURIComponent(
      atob(payloadBase64)
        .split("")
        .map((c) => "%" + ("00" + c.charCodeAt(0).toString(16)).slice(-2))
        .join("")
    );
    return JSON.parse(jsonPayload) as TokenPayload;
  } catch {
    return null;
  }
}

/**
 * Check whether a JWT access token is expired or within a safety buffer window.
 * Default safety buffer is 15 seconds to prevent race conditions during request flight.
 */
export function isTokenExpired(token: string | null, bufferSeconds = 15): boolean {
  if (!token) {
    return true;
  }
  const payload = decodeJwtPayload(token);
  if (!payload || !payload.exp) {
    // If no exp claim, treat token as invalid/expired
    return true;
  }
  const nowInSeconds = Math.floor(Date.now() / 1000);
  return payload.exp <= nowInSeconds + bufferSeconds;
}

