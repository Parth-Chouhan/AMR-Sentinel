import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import {
  HealthResponse,
  Laboratory,
  SurveillanceAlert,
  BaselineAssessment,
  DetectionRun,
} from "@/types/api";

/**
 * Health probe query — verifies backend API responsiveness and DB connection.
 */
export function useHealthCheck() {
  return useQuery<HealthResponse>({
    queryKey: ["health"],
    queryFn: async () => {
      return apiClient.get<HealthResponse>("/health");
    },
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // Background poll every minute
    retry: 2,
  });
}

/**
 * Laboratories query — returns laboratories in user's tenant organization.
 */
export function useLaboratories() {
  return useQuery<Laboratory[]>({
    queryKey: ["laboratories"],
    queryFn: async () => {
      return apiClient.get<Laboratory[]>("/laboratories");
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: 1,
  });
}

/**
 * Surveillance Alerts query — returns actionable alerts for the selected facility.
 */
export function useSurveillanceAlerts(laboratoryId: string | null) {
  return useQuery<SurveillanceAlert[]>({
    queryKey: ["alerts", laboratoryId],
    queryFn: async () => {
      if (!laboratoryId) return [];
      return apiClient.get<SurveillanceAlert[]>("/alerts", {
        laboratory_id: laboratoryId,
        limit: 10,
      });
    },
    enabled: Boolean(laboratoryId),
    staleTime: 60 * 1000, // 1 minute
    retry: 1,
  });
}

/**
 * Baseline Assessments query — returns evaluated baseline models for the selected facility.
 */
export function useBaselineAssessments(laboratoryId: string | null) {
  return useQuery<BaselineAssessment[]>({
    queryKey: ["baselines", laboratoryId],
    queryFn: async () => {
      if (!laboratoryId) return [];
      return apiClient.get<BaselineAssessment[]>("/baselines", {
        laboratory_id: laboratoryId,
        limit: 50,
      });
    },
    enabled: Boolean(laboratoryId),
    staleTime: 60 * 1000,
    retry: 1,
  });
}

/**
 * Detection Runs query — returns recent CUSUM surveillance detection execution records.
 */
export function useDetectionRuns(laboratoryId: string | null) {
  return useQuery<DetectionRun[]>({
    queryKey: ["detection-runs", laboratoryId],
    queryFn: async () => {
      if (!laboratoryId) return [];
      return apiClient.get<DetectionRun[]>("/detection/runs", {
        laboratory_id: laboratoryId,
        limit: 10,
      });
    },
    enabled: Boolean(laboratoryId),
    staleTime: 60 * 1000,
    retry: 1,
  });
}

