"use client";

import * as React from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { BaselineAssessment, BaselineEligibilityStatus } from "@/types/api";
import { Scale, ShieldCheck } from "lucide-react";

interface BaselineDetailDialogProps {
  assessment: BaselineAssessment | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function BaselineDetailDialog({
  assessment,
  open,
  onOpenChange,
}: BaselineDetailDialogProps) {
  if (!assessment) return null;

  const orgName = assessment.organism?.scientific_name || "Unknown Pathogen";
  const abxName = assessment.antibiotic?.name || "Unknown Antibiotic";

  const p0 = assessment.baseline_probability !== null ? (assessment.baseline_probability * 100).toFixed(2) : "—";
  const ciLower = assessment.ci_lower_95 !== null ? (assessment.ci_lower_95 * 100).toFixed(2) : "—";
  const ciUpper = assessment.ci_upper_95 !== null ? (assessment.ci_upper_95 * 100).toFixed(2) : "—";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Scale className="h-5 w-5 text-primary" />
            <DialogTitle className="text-base font-semibold">
              Baseline Statistical Assessment Details
            </DialogTitle>
          </div>
          <DialogDescription className="text-xs text-muted-foreground">
            Phase I historical calibration parameters, statistical tests, and integrity audit outcome.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 pt-1 text-xs">
          {/* Header Card */}
          <div className="flex items-center justify-between rounded-lg border border-border bg-card/40 p-3">
            <div>
              <p className="font-semibold text-foreground text-sm">
                {orgName} <span className="text-muted-foreground font-normal">/ {abxName}</span>
              </p>
              <p className="text-[11px] text-muted-foreground font-mono mt-0.5">
                ID: {assessment.id}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Badge
                variant={
                  assessment.integrity_status === BaselineEligibilityStatus.ACCEPTED
                    ? "success"
                    : assessment.integrity_status === BaselineEligibilityStatus.REVIEW
                    ? "warning"
                    : "destructive"
                }
                className="font-mono text-xs px-2 py-0.5"
              >
                {assessment.integrity_status}
              </Badge>
              {assessment.is_override_approved && (
                <Badge variant="outline" className="text-[10px] border-emerald-500/40 text-emerald-600 dark:text-emerald-400">
                  Override Approved
                </Badge>
              )}
            </div>
          </div>

          {/* Statistical Estimates */}
          <div className="grid grid-cols-3 gap-3 rounded-lg border border-border p-3 text-center">
            <div>
              <span className="text-[11px] text-muted-foreground block">Pooled Baseline Probability (p0)</span>
              <span className="text-xl font-bold font-mono text-foreground">{p0}%</span>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground block">Wilson 95% Confidence Interval</span>
              <span className="text-sm font-semibold font-mono text-foreground">
                [{ciLower}%, {ciUpper}%]
              </span>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground block">Sample Size (Resistant / Tested)</span>
              <span className="text-sm font-semibold font-mono text-foreground">
                {assessment.total_resistant} / {assessment.total_tested}
              </span>
            </div>
          </div>

          {/* Calibration Window & Coverage */}
          <div className="grid grid-cols-2 gap-3 rounded-lg border border-border/80 p-3">
            <div>
              <span className="text-[11px] text-muted-foreground">Calibration Window:</span>
              <p className="font-mono font-medium text-foreground">
                {assessment.calibration_start_month} &rarr; {assessment.calibration_end_month} ({assessment.calibration_months_count} mos)
              </p>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground">Observations Coverage:</span>
              <p className="font-mono font-medium text-foreground">
                {assessment.valid_observations_count} valid / {assessment.missing_observations_count} missing months
              </p>
            </div>
          </div>

          {/* Statistical Tests Results */}
          <div className="rounded-lg border border-border p-3 space-y-2">
            <span className="text-[11px] font-semibold text-foreground uppercase tracking-wider block">
              Statistical Stability Tests
            </span>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="flex items-center justify-between p-2 rounded bg-muted/40">
                <span>Logistic Trend Detection:</span>
                <span className="font-mono font-semibold">
                  {assessment.trend_detected ? (
                    <span className="text-amber-600 dark:text-amber-400">Detected (p={assessment.trend_p_value?.toFixed(3) ?? "—"})</span>
                  ) : (
                    <span className="text-emerald-600 dark:text-emerald-400">None (p={assessment.trend_p_value?.toFixed(3) ?? "—"})</span>
                  )}
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded bg-muted/40">
                <span>Pettitt Changepoint Detection:</span>
                <span className="font-mono font-semibold">
                  {assessment.changepoint_detected ? (
                    <span className="text-amber-600 dark:text-amber-400">Detected (p={assessment.changepoint_p_value?.toFixed(3) ?? "—"})</span>
                  ) : (
                    <span className="text-emerald-600 dark:text-emerald-400">None (p={assessment.changepoint_p_value?.toFixed(3) ?? "—"})</span>
                  )}
                </span>
              </div>
            </div>
          </div>

          {/* Assessment Reasons & Explanation */}
          {assessment.assessment_reasons && assessment.assessment_reasons.length > 0 && (
            <div className="rounded-lg border border-border bg-card/40 p-3 space-y-1.5">
              <span className="text-[11px] font-semibold text-foreground uppercase tracking-wider block">
                Integrity Evaluation Findings
              </span>
              <ul className="list-disc list-inside text-[11px] space-y-0.5 text-muted-foreground">
                {assessment.assessment_reasons.map((reason, i) => (
                  <li key={i}>{reason}</li>
                ))}
              </ul>
              {assessment.explanation && (
                <p className="text-[11px] text-muted-foreground italic mt-2 border-t border-border/40 pt-1">
                  &quot;{assessment.explanation}&quot;
                </p>
              )}
            </div>
          )}

          {/* Override Audit Section */}
          {assessment.is_override_approved && (
            <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 space-y-1.5 text-emerald-800 dark:text-emerald-300">
              <div className="flex items-center gap-1.5 font-semibold text-xs">
                <ShieldCheck className="h-4 w-4" />
                <span>Authorized Review Override Recorded</span>
              </div>
              <p className="text-[11px]">
                Justification: &quot;{assessment.override_justification}&quot;
              </p>
              <p className="text-[10px] font-mono text-emerald-700 dark:text-emerald-400">
                Timestamp: {assessment.override_timestamp ? new Date(assessment.override_timestamp).toLocaleString() : "—"}
              </p>
            </div>
          )}

          <div className="text-[10px] text-muted-foreground text-right font-mono">
            Algorithm Version: {assessment.algorithm_version}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

