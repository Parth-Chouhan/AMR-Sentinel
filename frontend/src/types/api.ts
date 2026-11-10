/**
 * AMR Sentinel — API TypeScript Definitions
 * Derived directly from docs/frontend_integration_spec.md
 * Corresponds to backend Pydantic models in app/schemas/
 */

export type UUID = string;

// ---------------------------------------------------------------------------
// 1. Authentication & System Users
// ---------------------------------------------------------------------------

export enum UserRole {
  GLOBAL_ADMIN = "GLOBAL_ADMIN",
  NETWORK_EPIDEMIOLOGIST = "NETWORK_EPIDEMIOLOGIST",
  LAB_DIRECTOR = "LAB_DIRECTOR",
  LAB_TECHNICIAN = "LAB_TECHNICIAN",
}

export enum LaboratoryPermission {
  READ_ONLY = "READ_ONLY",
  INGEST_DATA = "INGEST_DATA",
  MANAGE_ALERTS = "MANAGE_ALERTS",
  ADMIN = "ADMIN",
}

export interface User {
  id: UUID;
  organization_id: UUID;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LaboratoryMembership {
  id: UUID;
  user_id: UUID;
  laboratory_id: UUID;
  permission_level: LaboratoryPermission;
  created_at: string;
}

export interface UserWithMemberships extends User {
  memberships: LaboratoryMembership[];
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  user: User;
}

export interface TokenPayload {
  sub: string;
  org_id: string;
  role: string;
  exp?: number;
  iat?: number;
}

export interface HealthResponse {
  status: "healthy" | "unhealthy";
  version: string;
  database: "connected" | "disconnected";
}

// ---------------------------------------------------------------------------
// 2. Laboratories & References
// ---------------------------------------------------------------------------

export enum FacilityType {
  HOSPITAL_CLINICAL = "HOSPITAL_CLINICAL",
  REFERENCE_LAB = "REFERENCE_LAB",
  PUBLIC_HEALTH = "PUBLIC_HEALTH",
  COMMERCIAL_DIAGNOSTIC = "COMMERCIAL_DIAGNOSTIC",
  RESEARCH_INSTITUTE = "RESEARCH_INSTITUTE",
}

export interface Laboratory {
  id: UUID;
  organization_id: UUID;
  lab_code: string;
  name: string;
  facility_type: FacilityType;
  country: string;
  subregion: string | null;
  city: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LaboratoryCreate {
  lab_code: string;
  name: string;
  facility_type?: FacilityType;
  country: string;
  subregion?: string;
  city?: string;
  is_active?: boolean;
  organization_id?: UUID;
}

export interface LaboratoryUpdate {
  name?: string;
  facility_type?: FacilityType;
  country?: string;
  subregion?: string;
  city?: string;
  is_active?: boolean;
}

export interface Organism {
  id: UUID;
  tax_id: number;
  organism_group: string;
  scientific_name: string;
  genus: string;
  species: string;
  created_at: string;
}

export interface Antibiotic {
  id: UUID;
  name: string;
  code: string;
  drug_class: string;
  atc_code: string | null;
  created_at: string;
}

export interface TestingMethod {
  id: UUID;
  platform_name: string;
  method_type: string;
  is_automated: boolean;
  vendor: string | null;
}

export interface TestingStandard {
  id: UUID;
  standard_organization: string;
  standard_name: string;
  edition_or_version: string;
  publication_year: number;
}

// ---------------------------------------------------------------------------
// 3. AST Data Ingestion & Observations
// ---------------------------------------------------------------------------

export enum RawPhenotype {
  SUSCEPTIBLE = "SUSCEPTIBLE",
  INTERMEDIATE = "INTERMEDIATE",
  RESISTANT = "RESISTANT",
  NOT_DEFINED = "NOT_DEFINED",
}

export interface ASTObservationInput {
  laboratory_code?: string;
  laboratory_id?: UUID;
  isolate_id?: string;
  organism: string;
  antibiotic: string;
  collection_date: string;
  collection_date_precision?: "DAY" | "YEAR_MONTH" | "YEAR";
  test_date?: string;
  measurement_sign?: "<=" | "==" | ">=" | "<" | ">";
  mic_value_mg_l?: number;
  disk_zone_diameter_mm?: number;
  raw_phenotype: RawPhenotype;
  testing_method?: string;
  testing_standard?: string;
  standard_version?: string;
  vendor?: string;
  source_record_id?: string;
  source_dataset?: string;
}

export interface ASTBatchUploadRequest {
  laboratory_id?: UUID;
  observations: ASTObservationInput[];
}

export interface RowValidationFeedback {
  row_index: number;
  status: "ACCEPTED" | "REJECTED";
  isolate_id: string | null;
  source_record_id: string | null;
  field: string | null;
  rejection_reason: string | null;
}

export interface ASTIngestionJob {
  id: UUID;
  laboratory_id: UUID;
  status: "PENDING" | "PROCESSING" | "COMPLETED" | "FAILED";
  source_filename: string;
  source_format: "CSV" | "JSON";
  total_rows: number;
  accepted_rows: number;
  rejected_rows: number;
  validation_errors: RowValidationFeedback[] | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ASTObservation {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  testing_method_id: UUID | null;
  testing_standard_id: UUID | null;
  ingestion_job_id: UUID | null;
  isolate_identifier: string | null;
  specimen_type: string | null;
  collection_date: string;
  collection_date_precision: "DAY" | "YEAR_MONTH" | "YEAR";
  ast_test_date: string | null;
  measurement_sign: string | null;
  mic_value_mg_l: number | null;
  disk_zone_diameter_mm: number | null;
  raw_phenotype: RawPhenotype;
  is_interpretable: boolean;
  is_resistant: boolean;
  is_epidemiological_duplicate: boolean;
  vendor: string | null;
  standard_version: string | null;
  source_dataset: string;
  source_record_id: string | null;
  created_at: string;
  organism?: Organism;
  antibiotic?: Antibiotic;
}

// ---------------------------------------------------------------------------
// 4. Monthly Surveillance Aggregates
// ---------------------------------------------------------------------------

export interface MonthlyASTAggregate {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  year_month: string;
  month_index: number;
  n_tested: number;
  n_resistant: number;
  n_intermediate: number;
  n_susceptible: number;
  n_not_defined: number;
  n_excluded: number;
  raw_resistance_proportion: number;
  is_sparse_month: boolean;
  is_missing_month: boolean;
  created_at: string;
}

export interface MonthlyAggregationRequest {
  laboratory_id: UUID;
  organism_id?: UUID;
  antibiotic_id?: UUID;
  start_year_month?: string;
  end_year_month?: string;
}

// ---------------------------------------------------------------------------
// 5. Baseline Integrity Assessments & Overrides
// ---------------------------------------------------------------------------

export enum BaselineEligibilityStatus {
  ACCEPTED = "ACCEPTED",
  REVIEW = "REVIEW",
  REJECTED = "REJECTED",
}

export interface BaselineAssessmentRequest {
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  calibration_start_month?: string;
  force_reassess?: boolean;
}

export interface BaselineOverrideRequest {
  justification: string;
  is_research_override?: boolean;
}

export interface BaselineAssessment {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  calibration_start_month: string;
  calibration_end_month: string;
  calibration_months_count: number;
  valid_observations_count: number;
  missing_observations_count: number;
  total_tested: number;
  total_resistant: number;
  baseline_probability: number | null;
  ci_lower_95: number | null;
  ci_upper_95: number | null;
  integrity_status: BaselineEligibilityStatus;
  assessment_reasons: string[] | null;
  explanation: string | null;
  trend_detected: boolean;
  trend_p_value: number | null;
  changepoint_detected: boolean;
  changepoint_p_value: number | null;
  is_override_approved: boolean;
  override_approved_by_user_id: UUID | null;
  override_justification: string | null;
  override_timestamp: string | null;
  is_research_override: boolean;
  algorithm_version: string;
  created_at: string;
  laboratory?: Laboratory;
  organism?: Organism;
  antibiotic?: Antibiotic;
}

// ---------------------------------------------------------------------------
// 6. CUSUM Surveillance Runs & Alerts
// ---------------------------------------------------------------------------

export interface DetectionRunRequest {
  baseline_assessment_id: UUID;
  monitoring_start_month?: string;
  monitoring_end_month?: string;
  delta?: number;
  h?: number;
}

export interface DetectionRun {
  id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  baseline_assessment_id: UUID;
  monitoring_start_month: string;
  monitoring_end_month: string;
  detector_name: string;
  delta_parameter: number;
  h_threshold_parameter: number;
  scored_months_count: number;
  total_alerts_count: number;
  run_status: "COMPLETED" | "FAILED";
  executed_at: string;
  laboratory?: Laboratory;
  organism?: Organism;
  antibiotic?: Antibiotic;
}

export enum AlertStatus {
  NEW = "NEW",
  ACKNOWLEDGED = "ACKNOWLEDGED",
  UNDER_INVESTIGATION = "UNDER_INVESTIGATION",
  RESOLVED = "RESOLVED",
  DISMISSED = "DISMISSED",
}

export interface SurveillanceAlert {
  id: UUID;
  detection_run_id: UUID;
  laboratory_id: UUID;
  organism_id: UUID;
  antibiotic_id: UUID;
  alert_month: string;
  month_index: number;
  cusum_score: number;
  decision_threshold: number;
  observed_n_tested: number;
  observed_n_resistant: number;
  observed_proportion: number;
  baseline_probability: number;
  delta_parameter: number;
  alert_status: AlertStatus;
  investigation_notes: string | null;
  dismissal_reason: string | null;
  acknowledged_by_user_id: UUID | null;
  acknowledged_at: string | null;
  resolved_by_user_id: UUID | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
  laboratory?: Laboratory;
  organism?: Organism;
  antibiotic?: Antibiotic;
}

export interface AlertStatusUpdateRequest {
  status: AlertStatus;
  investigation_notes?: string;
  dismissal_reason?: string;
}

// ---------------------------------------------------------------------------
// 7. Standard API Errors
// ---------------------------------------------------------------------------

export interface APIValidationErrorItem {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface APIErrorResponse {
  detail: string | APIValidationErrorItem[];
}

