"use client";

import * as React from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { apiClient, ApiError } from "@/lib/api/client";
import { BaselineAssessment, BaselineEligibilityStatus, BaselineOverrideRequest } from "@/types/api";
import { ShieldAlert, AlertTriangle, RefreshCw, CheckCircle2 } from "lucide-react";

interface BaselineOverrideDialogProps {
  assessment: BaselineAssessment | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: (updated: BaselineAssessment) => void;
}

interface DialogContentInnerProps {
  assessment: BaselineAssessment;
  onOpenChange: (open: boolean) => void;
  onSuccess?: (updated: BaselineAssessment) => void;
}

function BaselineOverrideDialogContent({
  assessment,
  onOpenChange,
  onSuccess,
}: DialogContentInnerProps) {
  const [justification, setJustification] = React.useState("");
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  const isRejected = assessment.integrity_status === BaselineEligibilityStatus.REJECTED;
  const isAlreadyApproved = assessment.is_override_approved;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (justification.trim().length < 10) {
      setErrorMessage("Justification must be at least 10 characters detailing epidemiological rationale.");
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const payload: BaselineOverrideRequest = {
        justification: justification.trim(),
        is_research_override: true,
      };

      const updated = await apiClient.post<BaselineAssessment>(
        `/baselines/${assessment.id}/override`,
        payload
      );

      onOpenChange(false);
      onSuccess?.(updated);
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setErrorMessage(typeof err.detail === "string" ? err.detail : `Override failed with status ${err.status}`);
      } else if (err instanceof Error) {
        setErrorMessage(err.message || "Failed to submit baseline override.");
      } else {
        setErrorMessage("An unexpected error occurred during override.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <DialogContent className="max-w-xl">
      <DialogHeader>
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-5 w-5 text-amber-500" />
          <DialogTitle className="text-base font-semibold">
            Authorized Epidemiological Review Override
          </DialogTitle>
        </div>
        <DialogDescription className="text-xs text-muted-foreground">
          Authorize a baseline assessment flagged under REVIEW status to enable prospective CUSUM surveillance.
        </DialogDescription>
      </DialogHeader>

      {isRejected ? (
        <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-xs text-destructive space-y-2">
          <p className="font-bold flex items-center gap-1.5">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            REJECTED Baselines Cannot Be Overridden
          </p>
          <p className="leading-relaxed">
            This baseline failed historical integrity verification due to structural instability (changepoint or non-stationary linear trend detected). Under AMR Sentinel protocol, structural integrity failures cannot be overridden.
          </p>
          <div className="pt-2 flex justify-end">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => onOpenChange(false)}
              className="text-xs"
            >
              Close
            </Button>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4 pt-1 text-xs">
          {errorMessage && (
            <div className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-destructive text-xs">
              {errorMessage}
            </div>
          )}

          {/* Assessment Summary */}
          <div className="rounded-lg border border-border bg-card/40 p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-foreground">Target Baseline Assessment:</span>
              <Badge variant="outline" className="border-amber-500/30 bg-amber-500/10 text-amber-600 font-mono text-[11px]">
                {assessment.integrity_status}
              </Badge>
            </div>
            <div className="grid grid-cols-2 gap-2 text-[11px] text-muted-foreground font-mono">
              <div>Pathogen: {assessment.organism?.scientific_name || "Organism"}</div>
              <div>Antibiotic: {assessment.antibiotic?.name || "Antibiotic"}</div>
              <div>Window: {assessment.calibration_start_month} → {assessment.calibration_end_month}</div>
              <div>p₀: {assessment.baseline_probability !== null ? (assessment.baseline_probability * 100).toFixed(2) + "%" : "—"}</div>
            </div>

            {/* Assessment Flag Reasons */}
            {assessment.assessment_reasons && assessment.assessment_reasons.length > 0 && (
              <div className="border-t border-border pt-2 space-y-1">
                <span className="text-[11px] font-medium text-foreground">Integrity Flags:</span>
                <ul className="list-disc list-inside text-[11px] text-muted-foreground space-y-0.5">
                  {assessment.assessment_reasons.map((reason, idx) => (
                    <li key={idx}>{reason}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Active Override Status Notice */}
          {isAlreadyApproved && (
            <div className="rounded-md border border-emerald-500/30 bg-emerald-500/10 p-3 text-emerald-700 dark:text-emerald-400 space-y-1">
              <div className="flex items-center gap-1.5 font-medium">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                This baseline has an active approved override
              </div>
              <p className="text-[11px] text-muted-foreground">
                Submitting this form will update the audit log with the new clinical rationale.
              </p>
            </div>
          )}

          {/* Mandatory Justification */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label htmlFor="override-justification" className="font-medium text-foreground">
                Clinical / Epidemiological Justification <span className="text-destructive">*</span>
              </label>
              <span className="text-[11px] text-muted-foreground font-mono">
                {justification.trim().length} / 10 chars min
              </span>
            </div>
            <textarea
              id="override-justification"
              rows={4}
              value={justification}
              onChange={(e) => setJustification(e.target.value)}
              placeholder="Detail why prospective CUSUM surveillance is clinically sound despite historical integrity review flags (minimum 10 characters)..."
              className="w-full rounded-md border border-input bg-background p-2.5 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
            />
          </div>

          <div className="rounded-md border border-border bg-muted/40 p-2.5 text-[11px] text-muted-foreground">
            <p className="font-medium text-foreground mb-0.5">Audit Trail Notice:</p>
            Overrides are recorded with your user ID and timestamp in the permanent database audit log. Overriding allows Phase II prospective CUSUM surveillance runs to proceed.
          </div>

          <DialogFooter className="pt-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => onOpenChange(false)}
              disabled={isSubmitting}
              className="text-xs"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              size="sm"
              disabled={isSubmitting || justification.trim().length < 10}
              className="text-xs bg-amber-600 hover:bg-amber-700 text-white"
            >
              {isSubmitting ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 mr-1.5 animate-spin" />
                  Recording Override...
                </>
              ) : (
                "Authorize Override"
              )}
            </Button>
          </DialogFooter>
        </form>
      )}
    </DialogContent>
  );
}

export function BaselineOverrideDialog({
  assessment,
  open,
  onOpenChange,
  onSuccess,
}: BaselineOverrideDialogProps) {
  if (!assessment) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      {open && (
        <BaselineOverrideDialogContent
          assessment={assessment}
          onOpenChange={onOpenChange}
          onSuccess={onSuccess}
        />
      )}
    </Dialog>
  );
}
