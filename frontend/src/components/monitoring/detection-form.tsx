"use client";

import * as React from "react";
import { Play, AlertCircle, CheckCircle2, ShieldAlert, Lock, Info, Activity } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useBaselineAssessments } from "@/lib/api/queries";
import { apiClient, ApiError } from "@/lib/api/client";
import {
  BaselineEligibilityStatus,
  DetectionRun,
  DetectionRunRequest,
  Laboratory,
} from "@/types/api";

interface DetectionFormProps {
  laboratories: Laboratory[];
  selectedLabId: string | null;
  onRunCreated?: (run: DetectionRun) => void;
}

export function DetectionForm({
  laboratories,
  selectedLabId,
  onRunCreated,
}: DetectionFormProps) {
  const [userSelectedLabId, setUserSelectedLabId] = React.useState<string>("");
  const labId = userSelectedLabId || selectedLabId || laboratories[0]?.id || "";

  const [baselineAssessmentId, setBaselineAssessmentId] = React.useState<string>("");
  const [monitoringStartMonth, setMonitoringStartMonth] = React.useState<string>("");
  const [monitoringEndMonth, setMonitoringEndMonth] = React.useState<string>("");

  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [resultRun, setResultRun] = React.useState<DetectionRun | null>(null);

  // Fetch baselines for selected laboratory
  const baselinesQuery = useBaselineAssessments({
    laboratoryId: labId || null,
    limit: 100,
  });

  const baselines = React.useMemo(() => baselinesQuery.data || [], [baselinesQuery.data]);

  // Currently selected baseline object
  const selectedBaseline = React.useMemo(() => {
    return baselines.find((b) => b.id === baselineAssessmentId) || null;
  }, [baselines, baselineAssessmentId]);

  // Check eligibility of selected baseline
  const isBaselineEligible = React.useMemo(() => {
    if (!selectedBaseline) return false;
    if (selectedBaseline.integrity_status === BaselineEligibilityStatus.ACCEPTED) return true;
    if (
      selectedBaseline.integrity_status === BaselineEligibilityStatus.REVIEW &&
      selectedBaseline.is_override_approved
    ) {
      return true;
    }
    return false;
  }, [selectedBaseline]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!labId) {
      setErrorMessage("Please select a laboratory facility.");
      return;
    }
    if (!baselineAssessmentId) {
      setErrorMessage("Please select an approved baseline assessment.");
      return;
    }

    if (!selectedBaseline) {
      setErrorMessage("Selected baseline was not found.");
      return;
    }

    if (selectedBaseline.integrity_status === BaselineEligibilityStatus.REJECTED) {
      setErrorMessage(
        "REJECTED baselines are strictly prohibited from surveillance monitoring due to historical structural integrity failure."
      );
      return;
    }

    if (
      selectedBaseline.integrity_status === BaselineEligibilityStatus.REVIEW &&
      !selectedBaseline.is_override_approved
    ) {
      setErrorMessage(
        "REVIEW baseline requires an approved epidemiological review override before prospective monitoring can execute."
      );
      return;
    }

    // Optional format checks for YYYY-MM
    const ymRegex = /^\d{4}-(0[1-9]|1[0-2])$/;
    if (monitoringStartMonth.trim() && !ymRegex.test(monitoringStartMonth.trim())) {
      setErrorMessage("Monitoring start month must be in YYYY-MM format (e.g., 2024-01).");
      return;
    }
    if (monitoringEndMonth.trim() && !ymRegex.test(monitoringEndMonth.trim())) {
      setErrorMessage("Monitoring end month must be in YYYY-MM format (e.g., 2024-12).");
      return;
    }

    setErrorMessage(null);
    setIsSubmitting(true);

    try {
      const payload: DetectionRunRequest = {
        baseline_assessment_id: baselineAssessmentId,
        monitoring_start_month: monitoringStartMonth.trim() || undefined,
        monitoring_end_month: monitoringEndMonth.trim() || undefined,
        delta: 0.10, // Frozen parameter
        h: 8.0,     // Frozen parameter
      };

      const run = await apiClient.post<DetectionRun>("/detection/execute", payload);
      setResultRun(run);
      if (onRunCreated) {
        onRunCreated(run);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(err.message || "Failed to execute detection run.");
      } else {
        setErrorMessage("An unexpected error occurred executing surveillance monitoring.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <form onSubmit={handleSubmit}>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              <CardTitle className="text-base font-semibold">
                Execute Sequential CUSUM Surveillance Run
              </CardTitle>
            </div>
            <CardDescription className="text-xs">
              Phase II prospective surveillance using sequential binomial log-likelihood ratio CUSUM against a validated Phase I baseline.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4 text-xs">
            {errorMessage && (
              <div className="flex items-start gap-2 rounded-md border border-rose-500/40 bg-rose-500/10 p-3 text-rose-600 dark:text-rose-400">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <div className="text-xs space-y-1">
                  <p className="font-semibold">Execution Blocked</p>
                  <p>{errorMessage}</p>
                </div>
              </div>
            )}

            {/* Laboratory Selector */}
            <div className="space-y-1.5">
              <label htmlFor="cusum-lab-select" className="font-medium text-foreground">
                Laboratory Facility <span className="text-rose-500">*</span>
              </label>
              <select
                id="cusum-lab-select"
                value={labId}
                onChange={(e) => {
                  setUserSelectedLabId(e.target.value);
                  setBaselineAssessmentId("");
                }}
                className="h-9 w-full rounded-md border border-input bg-background px-3 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">Select a laboratory facility...</option>
                {laboratories.map((lab) => (
                  <option key={lab.id} value={lab.id}>
                    {lab.name} ({lab.lab_code})
                  </option>
                ))}
              </select>
            </div>

            {/* Baseline Assessment Selector */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label htmlFor="cusum-baseline-select" className="font-medium text-foreground">
                  Reference Phase I Baseline Model <span className="text-rose-500">*</span>
                </label>
                <span className="text-[11px] text-muted-foreground">
                  Only ACCEPTED or Approved REVIEW baselines eligible
                </span>
              </div>

              <select
                id="cusum-baseline-select"
                value={baselineAssessmentId}
                onChange={(e) => setBaselineAssessmentId(e.target.value)}
                disabled={!labId || baselinesQuery.isLoading}
                className="h-9 w-full rounded-md border border-input bg-background px-3 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">
                  {baselinesQuery.isLoading
                    ? "Loading available facility baselines..."
                    : baselines.length === 0
                    ? "No baselines found for selected facility"
                    : "Select a calibrated baseline assessment..."}
                </option>
                {baselines.map((b) => {
                  const orgName = b.organism?.scientific_name || "Organism";
                  const abxName = b.antibiotic?.name || "Antibiotic";
                  const p0 = b.baseline_probability !== null ? `${(b.baseline_probability * 100).toFixed(1)}%` : "—";
                  const statusLabel =
                    b.integrity_status === BaselineEligibilityStatus.ACCEPTED
                      ? "ACCEPTED"
                      : b.integrity_status === BaselineEligibilityStatus.REVIEW
                      ? b.is_override_approved
                        ? "REVIEW (OVERRIDDEN)"
                        : "REVIEW (PENDING APPROVAL)"
                      : "REJECTED (INELIGIBLE)";

                  return (
                    <option key={b.id} value={b.id}>
                      [{statusLabel}] {orgName} / {abxName} (p₀={p0}, calib: {b.calibration_start_month} → {b.calibration_end_month})
                    </option>
                  );
                })}
              </select>

              {/* Baseline Eligibility Warning / Notice */}
              {selectedBaseline && (
                <div className="mt-2 rounded-md border border-border bg-card/60 p-3 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-foreground">Selected Model Status:</span>
                    {selectedBaseline.integrity_status === BaselineEligibilityStatus.ACCEPTED && (
                      <Badge variant="outline" className="border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 gap-1">
                        <CheckCircle2 className="h-3 w-3" />
                        Eligible for Surveillance
                      </Badge>
                    )}
                    {selectedBaseline.integrity_status === BaselineEligibilityStatus.REVIEW && selectedBaseline.is_override_approved && (
                      <Badge variant="outline" className="border-amber-500/30 bg-amber-500/15 text-amber-700 dark:text-amber-400 gap-1">
                        <ShieldAlert className="h-3 w-3" />
                        Approved Epidemiological Override
                      </Badge>
                    )}
                    {selectedBaseline.integrity_status === BaselineEligibilityStatus.REVIEW && !selectedBaseline.is_override_approved && (
                      <Badge variant="outline" className="border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400 gap-1">
                        <AlertCircle className="h-3 w-3" />
                        Ineligible: Review Pending
                      </Badge>
                    )}
                    {selectedBaseline.integrity_status === BaselineEligibilityStatus.REJECTED && (
                      <Badge variant="outline" className="border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400 gap-1">
                        <Lock className="h-3 w-3" />
                        Ineligible: Structural Integrity Failure
                      </Badge>
                    )}
                  </div>

                  <p className="text-[11px] text-muted-foreground font-mono">
                    Baseline Window: {selectedBaseline.calibration_start_month} → {selectedBaseline.calibration_end_month} &bull; Valid observations: {selectedBaseline.valid_observations_count}
                  </p>

                  {!isBaselineEligible && (
                    <p className="text-[11px] text-rose-600 dark:text-rose-400 font-medium">
                      {selectedBaseline.integrity_status === BaselineEligibilityStatus.REJECTED
                        ? "REJECTED baselines cannot be used under any circumstances. Historical trend or changepoint failure invalidates prospective monitoring."
                        : "Baselines in REVIEW status require formal clinical justification override before CUSUM surveillance can be triggered."}
                    </p>
                  )}
                </div>
              )}
            </div>

            {/* Prospective Monitoring Period (Optional) */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 pt-1">
              <div className="space-y-1.5">
                <label htmlFor="cusum-start-month" className="font-medium text-foreground">
                  Prospective Start Month (Optional)
                </label>
                <Input
                  id="cusum-start-month"
                  placeholder="YYYY-MM (e.g. 2024-01)"
                  value={monitoringStartMonth}
                  onChange={(e) => setMonitoringStartMonth(e.target.value)}
                  className="h-9 font-mono text-xs"
                />
                <p className="text-[11px] text-muted-foreground">
                  Defaults to the first aggregate month following calibration window.
                </p>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="cusum-end-month" className="font-medium text-foreground">
                  Prospective End Month (Optional)
                </label>
                <Input
                  id="cusum-end-month"
                  placeholder="YYYY-MM (e.g. 2024-12)"
                  value={monitoringEndMonth}
                  onChange={(e) => setMonitoringEndMonth(e.target.value)}
                  className="h-9 font-mono text-xs"
                />
                <p className="text-[11px] text-muted-foreground">
                  Defaults to the latest available monthly aggregate.
                </p>
              </div>
            </div>

            {/* Frozen Statistical Research Parameters (Read-Only) */}
            <div className="rounded-lg border border-border bg-muted/30 p-3 space-y-2">
              <div className="flex items-center gap-2">
                <Lock className="h-4 w-4 text-muted-foreground" />
                <span className="font-semibold text-foreground text-xs">
                  Frozen Surveillance Engine Parameters
                </span>
                <Badge variant="secondary" className="font-mono text-[10px] ml-auto">
                  Research Engine Spec
                </Badge>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-1">
                <div className="rounded border border-border/70 bg-card/60 p-2">
                  <div className="text-[11px] text-muted-foreground">Shift Parameter (δ)</div>
                  <div className="text-sm font-mono font-semibold text-foreground">0.10</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5">
                    Target absolute resistance increase (+10%)
                  </div>
                </div>

                <div className="rounded border border-border/70 bg-card/60 p-2">
                  <div className="text-[11px] text-muted-foreground">Threshold (h)</div>
                  <div className="text-sm font-mono font-semibold text-foreground">8.0</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5">
                    Log-likelihood ratio alarm cutoff (S_t ≥ h)
                  </div>
                </div>
              </div>

              <div className="flex items-start gap-1.5 text-[11px] text-muted-foreground pt-1">
                <Info className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                <p>
                  Parameters are fixed according to epidemiological validation protocols and cannot be altered during execution.
                </p>
              </div>
            </div>
          </CardContent>

          <CardFooter className="flex items-center justify-between border-t border-border pt-4">
            <span className="text-[11px] text-muted-foreground">
              Sequential likelihood evaluations skip sparse months without zero-filling.
            </span>
            <Button
              type="submit"
              size="sm"
              disabled={isSubmitting || !labId || !baselineAssessmentId || !isBaselineEligible}
              className="text-xs"
            >
              {isSubmitting ? (
                <>
                  <div className="animate-spin inline-block h-3.5 w-3.5 border-2 border-background border-t-transparent rounded-full mr-1.5" />
                  Running CUSUM Surveillance...
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5 mr-1.5" />
                  Execute Surveillance Run
                </>
              )}
            </Button>
          </CardFooter>
        </form>
      </Card>

      {/* Immediate Run Outcome Card */}
      {resultRun && (
        <Card className="border-primary/40 bg-card">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                <CardTitle className="text-sm font-semibold text-foreground">
                  CUSUM Surveillance Run Executed Successfully
                </CardTitle>
              </div>
              <Badge variant="outline" className="font-mono text-xs">
                Status: {resultRun.run_status}
              </Badge>
            </div>
            <CardDescription className="text-xs font-mono">
              Run ID: {resultRun.id}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded border border-border p-2">
                <span className="text-[11px] text-muted-foreground">Monitoring Window</span>
                <p className="font-mono font-medium text-foreground mt-0.5">
                  {resultRun.monitoring_start_month} → {resultRun.monitoring_end_month}
                </p>
              </div>

              <div className="rounded border border-border p-2">
                <span className="text-[11px] text-muted-foreground">Scored Months</span>
                <p className="font-mono font-medium text-foreground mt-0.5">
                  {resultRun.scored_months_count} months
                </p>
              </div>

              <div className="rounded border border-border p-2">
                <span className="text-[11px] text-muted-foreground">Total Alerts Raised</span>
                <p className={`font-mono font-medium mt-0.5 ${resultRun.total_alerts_count > 0 ? "text-rose-600 dark:text-rose-400 font-bold" : "text-emerald-600 dark:text-emerald-400"}`}>
                  {resultRun.total_alerts_count} alerts
                </p>
              </div>

              <div className="rounded border border-border p-2">
                <span className="text-[11px] text-muted-foreground">Detector Algorithm</span>
                <p className="font-mono font-medium text-foreground mt-0.5 truncate">
                  {resultRun.detector_name}
                </p>
              </div>
            </div>

            <div className="rounded-md border border-border bg-muted/20 p-3 text-muted-foreground text-[11px]">
              Surveillance alarms represent sequential statistical threshold exceedances (S_t ≥ 8.0) against historical baseline resistance. Alerts are logged into the surveillance alerts registry for epidemiological review.
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
