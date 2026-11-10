import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import {
  HealthResponse,
  Laboratory,
  SurveillanceAlert,
  BaselineAssessment,
  DetectionRun,
  ASTObservation,
  MonthlyASTAggregate,
  ASTIngestionJob,
  Organism,
  Antibiotic,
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
 * Organisms reference taxonomy dictionary query.
 */
export function useOrganisms() {
  return useQuery<Organism[]>({
    queryKey: ["references", "organisms"],
    queryFn: async () => {
      return apiClient.get<Organism[]>("/references/organisms");
    },
    staleTime: 15 * 60 * 1000, // 15 minutes
    retry: 1,
  });
}

/**
 * Antibiotics reference agent dictionary query.
 */
export function useAntibiotics() {
  return useQuery<Antibiotic[]>({
    queryKey: ["references", "antibiotics"],
    queryFn: async () => {
      return apiClient.get<Antibiotic[]>("/references/antibiotics");
    },
    staleTime: 15 * 60 * 1000, // 15 minutes
    retry: 1,
  });
}

export interface AlertQueryParams {
  laboratoryId: string | null;
  alertStatus?: string;
  organismId?: string;
  antibioticId?: string;
  limit?: number;
  offset?: number;
}

/**
 * Surveillance Alerts query — returns actionable alerts for the selected facility.
 */
export function useSurveillanceAlerts(paramsOrLabId: AlertQueryParams | string | null) {
  const params: AlertQueryParams =
    typeof paramsOrLabId === "string" || paramsOrLabId === null
      ? { laboratoryId: paramsOrLabId }
      : paramsOrLabId;

  return useQuery<SurveillanceAlert[]>({
    queryKey: ["alerts", params],
    queryFn: async () => {
      if (!params.laboratoryId) return [];
      return apiClient.get<SurveillanceAlert[]>("/alerts", {
        laboratory_id: params.laboratoryId,
        alert_status: params.alertStatus || undefined,
        organism_id: params.organismId || undefined,
        antibiotic_id: params.antibioticId || undefined,
        limit: params.limit ?? 50,
        offset: params.offset ?? 0,
      });
    },
    enabled: Boolean(params.laboratoryId),
    staleTime: 60 * 1000, // 1 minute
    retry: 1,
  });
}

/**
 * Single Alert query — returns detailed metadata for a specific alert.
 */
export function useAlert(alertId: string | null) {
  return useQuery<SurveillanceAlert>({
    queryKey: ["alert", alertId],
    queryFn: async () => {
      if (!alertId) throw new Error("Alert ID required");
      return apiClient.get<SurveillanceAlert>(`/alerts/${alertId}`);
    },
    enabled: Boolean(alertId),
    staleTime: 60 * 1000,
    retry: 1,
  });
}

export interface BaselineQueryParams {
  laboratoryId: string | null;
  organismId?: string;
  antibioticId?: string;
  integrityStatus?: string;
  limit?: number;
  offset?: number;
}

/**
 * Baseline Assessments query — returns evaluated baseline models for the selected facility.
 */
export function useBaselineAssessments(paramsOrLabId: BaselineQueryParams | string | null) {
  const params: BaselineQueryParams =
    typeof paramsOrLabId === "string" || paramsOrLabId === null
      ? { laboratoryId: paramsOrLabId }
      : paramsOrLabId;

  return useQuery<BaselineAssessment[]>({
    queryKey: ["baselines", params],
    queryFn: async () => {
      if (!params.laboratoryId) return [];
      return apiClient.get<BaselineAssessment[]>("/baselines", {
        laboratory_id: params.laboratoryId,
        organism_id: params.organismId || undefined,
        antibiotic_id: params.antibioticId || undefined,
        integrity_status: params.integrityStatus || undefined,
        limit: params.limit ?? 50,
        offset: params.offset ?? 0,
      });
    },
    enabled: Boolean(params.laboratoryId),
    staleTime: 60 * 1000,
    retry: 1,
  });
}

export interface DetectionRunQueryParams {
  laboratoryId: string | null;
  organismId?: string;
  antibioticId?: string;
  limit?: number;
  offset?: number;
}

/**
 * Detection Runs query — returns recent CUSUM surveillance detection execution records.
 */
export function useDetectionRuns(paramsOrLabId: DetectionRunQueryParams | string | null) {
  const params: DetectionRunQueryParams =
    typeof paramsOrLabId === "string" || paramsOrLabId === null
      ? { laboratoryId: paramsOrLabId }
      : paramsOrLabId;

  return useQuery<DetectionRun[]>({
    queryKey: ["detection-runs", params],
    queryFn: async () => {
      if (!params.laboratoryId) return [];
      return apiClient.get<DetectionRun[]>("/detection/runs", {
        laboratory_id: params.laboratoryId,
        organism_id: params.organismId || undefined,
        antibiotic_id: params.antibioticId || undefined,
        limit: params.limit ?? 50,
        offset: params.offset ?? 0,
      });
    },
    enabled: Boolean(params.laboratoryId),
    staleTime: 60 * 1000,
    retry: 1,
  });
}

export interface ObservationQueryParams {
  laboratoryId: string | null;
  organismId?: string;
  antibioticId?: string;
  rawPhenotype?: string;
  limit?: number;
  offset?: number;
}

/**
 * AST Observations query — server-side paginated and filtered transactional observations.
 */
export function useASTObservations(params: ObservationQueryParams) {
  return useQuery<ASTObservation[]>({
    queryKey: ["ast-observations", params],
    queryFn: async () => {
      if (!params.laboratoryId) return [];
      return apiClient.get<ASTObservation[]>("/ast/observations", {
        laboratory_id: params.laboratoryId,
        organism_id: params.organismId || undefined,
        antibiotic_id: params.antibioticId || undefined,
        raw_phenotype: params.rawPhenotype || undefined,
        limit: params.limit ?? 50,
        offset: params.offset ?? 0,
      });
    },
    enabled: Boolean(params.laboratoryId),
    staleTime: 30 * 1000,
    retry: 1,
  });
}

export interface AggregateQueryParams {
  laboratoryId: string | null;
  organismId?: string;
  antibioticId?: string;
  yearMonth?: string;
}

/**
 * Monthly AST Aggregates query — retrieves pre-aggregated surveillance rollups.
 */
export function useMonthlyAggregates(params: AggregateQueryParams) {
  return useQuery<MonthlyASTAggregate[]>({
    queryKey: ["monthly-aggregates", params],
    queryFn: async () => {
      if (!params.laboratoryId) return [];
      return apiClient.get<MonthlyASTAggregate[]>("/ast/aggregates", {
        laboratory_id: params.laboratoryId,
        organism_id: params.organismId || undefined,
        antibiotic_id: params.antibioticId || undefined,
        year_month: params.yearMonth || undefined,
      });
    },
    enabled: Boolean(params.laboratoryId),
    staleTime: 60 * 1000,
    retry: 1,
  });
}

/**
 * Ingestion Job report query — polls or fetches a specific batch upload / CSV processing job.
 */
export function useIngestionJob(jobId: string | null) {
  return useQuery<ASTIngestionJob>({
    queryKey: ["ingestion-job", jobId],
    queryFn: async () => {
      if (!jobId) throw new Error("Job ID required");
      return apiClient.get<ASTIngestionJob>(`/ast/ingestion-jobs/${jobId}`);
    },
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "PENDING" || status === "PROCESSING" ? 2000 : false;
    },
  });
}
