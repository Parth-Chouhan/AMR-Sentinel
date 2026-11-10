"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { UserWithMemberships, LoginRequest, TokenResponse } from "@/types/api";
import { apiClient, ApiError } from "@/lib/api/client";
import { isTokenExpired } from "@/lib/auth/jwt";

export interface AuthContextType {
  user: UserWithMemberships | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
}

const AuthContext = React.createContext<AuthContextType | undefined>(undefined);

const TOKEN_STORAGE_KEY = "amr_access_token";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = React.useState<UserWithMemberships | null>(null);
  const [token, setTokenState] = React.useState<string | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);

  const clearSession = React.useCallback(() => {
    if (typeof window !== "undefined") {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
    apiClient.setToken(null);
    setTokenState(null);
    setUser(null);
  }, []);

  const logout = React.useCallback(() => {
    clearSession();
    router.replace("/login");
  }, [clearSession, router]);

  const refreshProfile = React.useCallback(async () => {
    try {
      const profile = await apiClient.get<UserWithMemberships>("/users/me");
      setUser(profile);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
      }
      throw err;
    }
  }, [clearSession]);

  // Initial session restoration on mount
  React.useEffect(() => {
    // Register 401 handler on apiClient
    apiClient.setOnUnauthorized(() => {
      clearSession();
    });

    const initAuth = async () => {
      try {
        const storedToken = typeof window !== "undefined" ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
        if (!storedToken || isTokenExpired(storedToken)) {
          clearSession();
          setIsLoading(false);
          return;
        }

        // Active token detected
        apiClient.setToken(storedToken);
        setTokenState(storedToken);

        // Fetch current user with memberships
        const profile = await apiClient.get<UserWithMemberships>("/users/me");
        setUser(profile);
      } catch {
        clearSession();
      } finally {
        setIsLoading(false);
      }
    };

    initAuth();
  }, [clearSession]);

  const login = React.useCallback(
    async (credentials: LoginRequest) => {
      setIsLoading(true);
      try {
        const tokenResp = await apiClient.post<TokenResponse>("/auth/login", credentials);
        const accessToken = tokenResp.access_token;

        if (typeof window !== "undefined") {
          localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
        }
        apiClient.setToken(accessToken);
        setTokenState(accessToken);

        // Fetch full profile including laboratory memberships
        const profile = await apiClient.get<UserWithMemberships>("/users/me");
        setUser(profile);
      } catch (err) {
        clearSession();
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    [clearSession]
  );

  const value = React.useMemo<AuthContextType>(
    () => ({
      user,
      token,
      isLoading,
      isAuthenticated: Boolean(token && user),
      login,
      logout,
      refreshProfile,
    }),
    [user, token, isLoading, login, logout, refreshProfile]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextType {
  const context = React.useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

