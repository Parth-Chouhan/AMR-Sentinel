"use client";

import * as React from "react";
import { Scale, AlertCircle, CheckCircle2, RefreshCw, Info } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useOrganisms, useAntibiotics } from "@/lib/api/queries";
import { apiClient, ApiError } from "@/lib/api/client";
import {
  BaselineAssessment,
  BaselineAssessmentRequest,
  BaselineEligibilityStatus,
  Laboratory,
} from "@/types/api";

interface BaselineAssessFormProps {
  laboratories: Laboratory[];
  selectedLabId: string | null;
  onAssessmentCreated?: (assessment: BaselineAssessment) => void;
}

export function BaselineAssessForm({
  laboratories,
  selectedLabId,
  onAssessmentCreated,
}: BaselineAssessFormProps) {
  const [userSelectedLabId, setUserSelectedLabId] = React.useState<string>("");
  const labId = userSelectedLabId || selectedLabId || laboratories[0]?.id || "";

  const [organismId, setOrganismId] = React.useState<string>("");
  const [antibioticId, setAntibioticId] = React.useState<string>("");
  const [calibrationStartMonth, setCalibrationStartMonth] = React.useState<string>("");
  const [forceReassess, setForceReassess] = React.useState(false);

  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [resultAssessment, setResultAssessment] = React.useState<BaselineAssessment | null>(null);

  const organismsQuery = useOrganisms();
  const antibioticsQuery = useAntibiotics();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!labId) {
      setErrorMessage("Please select a target laboratory facility.");
      return;
    }
    if (!organismId || !antibioticId) {
      setErrorMessage("Please select both a pathogen and an antimicrobial agent.");
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);
    setResultAssessment(null);

    try {
      const payload: BaselineAssessmentRequest = {
        laboratory_id: labId,
        organism_id: organismId,
        antibiotic_id: antibioticId,
        calibration_start_month: calibrationStartMonth || undefined,
        force_reassess: forceReassess,
      };

      const assessment = await apiClient.post<BaselineAssessment>(
        "/baselines/assess",
        payload
      );

      setResultAssessment(assessment);
      onAssessmentCreated?.(assessment);
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setErrorMessage(typeof err.detail === "string" ? err.detail : `Assessment failed with status ${err.status}`);
      } else if (err instanceof Error) {
        setErrorMessage(err.message || "Failed to initiate baseline evaluation.");
      } else {
        setErrorMessage("An unexpected baseline assessment error occurred.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base font-semibold">Initiate Baseline Integrity Screening</CardTitle>
              <CardDescription className="text-xs">
                Screen historical monthly aggregates across a 12-month calibration window for sample sufficiency, coverage, trends, and changepoints.
              </CardDescription>
            </div>
            <Badge variant="outline" className="font-mono text-[10px]">
              POST /api/v1/baselines/assess
            </Badge>
          </div>
        </CardHeader>

        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {/* Facility Select */}
              <div className="space-y-1.5">
                <label htmlFor="assess-lab-select" className="text-xs font-medium text-foreground">
                  Target Facility
                </label>
                <select
                  id="assess-lab-select"
                  value={labId}
                  onChange={(e) => setUserSelectedLabId(e.target.value)}
                  disabled={isSubmitting}
                  className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
                >
                  <option value="" disabled>Select laboratory...</option>
                  {laboratories.map((lab) => (
                    <option key={lab.id} value={lab.id}>
                      {lab.lab_code} — {lab.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Organism Select */}
              <div className="space-y-1.5">
                <label htmlFor="assess-organism-select" className="text-xs font-medium text-foreground">
                  Pathogen (Organism)
                </label>
                <select
                  id="assess-organism-select"
                  value={organismId}
                  onChange={(e) => setOrganismId(e.target.value)}
                  disabled={isSubmitting}
                  className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
                >
                  <option value="">Select pathogen...</option>
                  {organismsQuery.data?.map((org) => (
                    <option key={org.id} value={org.id}>
                      {org.scientific_name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Antibiotic Select */}
              <div className="space-y-1.5">
                <label htmlFor="assess-antibiotic-select" className="text-xs font-medium text-foreground">
                  Antimicrobial Agent
                </label>
                <select
                  id="assess-antibiotic-select"
                  value={antibioticId}
                  onChange={(e) => setAntibioticId(e.target.value)}
                  disabled={isSubmitting}
                  className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
                >
                  <option value="">Select antibiotic...</option>
                  {antibioticsQuery.data?.map((abx) => (
                    <option key={abx.id} value={abx.id}>
                      {abx.name} ({abx.code})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 pt-1">
              {/* Optional Calibration Start Month */}
              <div className="space-y-1.5">
                <label htmlFor="calibration-start" className="text-xs font-medium text-foreground">
                  Calibration Start Month (Optional, YYYY-MM)
                </label>
                <Input
                  id="calibration-start"
                  type="text"
                  placeholder="e.g. 2024-01 (defaults to earliest 12 months)"
                  pattern="^\d{4}-\d{2}$"
                  value={calibrationStartMonth}
                  onChange={(e) => setCalibrationStartMonth(e.target.value)}
                  disabled={isSubmitting}
                  className="h-8 font-mono text-xs"
                />
              </div>

              {/* Force Reassess Checkbox */}
              <div className="flex items-center pt-5">
                <label className="flex items-center gap-2 cursor-pointer text-xs">
                  <input
                    type="checkbox"
                    checked={forceReassess}
                    onChange={(e) => setForceReassess(e.target.checked)}
                    disabled={isSubmitting}
                    className="rounded border-input text-primary focus:ring-primary"
                  />
                  <span className="font-medium text-foreground">Force re-evaluation of existing baseline</span>
                </label>
              </div>
            </div>

            {/* Scientific Requirements Callout */}
            <div className="flex items-start gap-2.5 rounded-lg border border-border bg-card/40 p-3 text-xs text-muted-foreground">
              <Info className="h-4 w-4 text-primary shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-foreground">Phase I Calibration Standards:</p>
                <p className="text-[11px] mt-0.5">
                  Evaluates 12 consecutive historical monthly aggregates. Requires &ge;6 valid months, &ge;75% observations coverage, and &ge;100 total tested isolates. Screens for non-random temporal drift using logistic trend tests and Pettitt changepoint statistics ($\alpha = 0.05$).
                </p>
              </div>
            </div>

            {errorMessage && (
              <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-xs text-destructive">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}
          </CardContent>

          <CardFooter className="flex justify-between border-t border-border/50 pt-3">
            <span className="text-[11px] text-muted-foreground">
              Evaluated by BaselineIntegrityEngine (Milestone 5.1/6 frozen algorithms)
            </span>
            <Button
              type="submit"
              disabled={!labId || !organismId || !antibioticId || isSubmitting}
              className="text-xs gap-1.5"
            >
              {isSubmitting ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  Evaluating Baseline...
                </>
              ) : (
                <>
                  <Scale className="h-3.5 w-3.5" />
                  Evaluate Baseline Integrity
                </>
              )}
            </Button>
          </CardFooter>
        </form>
      </Card>

      {/* Immediate Result Card */}
      {resultAssessment && (
        <Card className="border-border">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                <CardTitle className="text-sm font-semibold">
                  Baseline Evaluation Complete
                </CardTitle>
              </div>
              <Badge
                variant={
                  resultAssessment.integrity_status === BaselineEligibilityStatus.ACCEPTED
                    ? "success"
                    : resultAssessment.integrity_status === BaselineEligibilityStatus.REVIEW
                    ? "warning"
                    : "destructive"
                }
                className="font-mono text-xs px-2"
              >
                {resultAssessment.integrity_status}
              </Badge>
            </div>
            <CardDescription className="text-xs">
              Calibration Window: {resultAssessment.calibration_start_month} &rarr; {resultAssessment.calibration_end_month} ({resultAssessment.calibration_months_count} months)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="grid grid-cols-3 gap-3 text-center border-y border-border/50 py-3">
              <div>
                <span className="text-muted-foreground text-[11px]">Pooled Baseline (p0)</span>
                <p className="text-lg font-bold font-mono text-foreground">
                  {resultAssessment.baseline_probability !== null ? `${(resultAssessment.baseline_probability * 100).toFixed(2)}%` : "—"}
                </p>
              </div>
              <div>
                <span className="text-muted-foreground text-[11px]">Wilson 95% CI</span>
                <p className="text-xs font-mono font-semibold text-foreground pt-1">
                  [{resultAssessment.ci_lower_95 !== null ? `${(resultAssessment.ci_lower_95 * 100).toFixed(2)}%` : "—"},{" "}
                  {resultAssessment.ci_upper_95 !== null ? `${(resultAssessment.ci_upper_95 * 100).toFixed(2)}%` : "—"}]
                </p>
              </div>
              <div>
                <span className="text-muted-foreground text-[11px]">Sample Size</span>
                <p className="text-xs font-mono font-semibold text-foreground pt-1">
                  {resultAssessment.total_resistant} / {resultAssessment.total_tested} tested
                </p>
              </div>
            </div>

            {resultAssessment.assessment_reasons && resultAssessment.assessment_reasons.length > 0 && (
              <div className="rounded-lg border border-border bg-card/40 p-3 space-y-1">
                <span className="font-semibold text-foreground text-[11px] block">Evaluation Findings:</span>
                <ul className="list-disc list-inside text-[11px] text-muted-foreground space-y-0.5">
                  {resultAssessment.assessment_reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

