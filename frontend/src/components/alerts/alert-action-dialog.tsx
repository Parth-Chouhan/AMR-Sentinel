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
import { AlertStatus, AlertStatusUpdateRequest, SurveillanceAlert } from "@/types/api";
import {
  Bell,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  RefreshCw,
  Search,
  XCircle,
  FileText,
} from "lucide-react";

export const ALLOWED_ALERT_TRANSITIONS: Record<AlertStatus, AlertStatus[]> = {
  [AlertStatus.NEW]: [
    AlertStatus.ACKNOWLEDGED,
    AlertStatus.UNDER_INVESTIGATION,
    AlertStatus.RESOLVED,
    AlertStatus.DISMISSED,
  ],
  [AlertStatus.ACKNOWLEDGED]: [
    AlertStatus.UNDER_INVESTIGATION,
    AlertStatus.RESOLVED,
    AlertStatus.DISMISSED,
  ],
  [AlertStatus.UNDER_INVESTIGATION]: [
    AlertStatus.ACKNOWLEDGED,
    AlertStatus.RESOLVED,
    AlertStatus.DISMISSED,
  ],
  [AlertStatus.RESOLVED]: [
    AlertStatus.UNDER_INVESTIGATION,
    AlertStatus.ACKNOWLEDGED,
  ],
  [AlertStatus.DISMISSED]: [
    AlertStatus.UNDER_INVESTIGATION,
    AlertStatus.ACKNOWLEDGED,
  ],
};

interface AlertActionDialogProps {
  alert: SurveillanceAlert | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: (updatedAlert: SurveillanceAlert) => void;
}

interface DialogContentInnerProps {
  alert: SurveillanceAlert;
  onOpenChange: (open: boolean) => void;
  onSuccess?: (updatedAlert: SurveillanceAlert) => void;
}

function AlertActionDialogContent({
  alert,
  onOpenChange,
  onSuccess,
}: DialogContentInnerProps) {
  const allowedTransitions = ALLOWED_ALERT_TRANSITIONS[alert.alert_status] || [];

  const [targetStatus, setTargetStatus] = React.useState<AlertStatus | "">(
    allowedTransitions[0] || ""
  );
  const [investigationNotes, setInvestigationNotes] = React.useState(
    alert.investigation_notes || ""
  );
  const [dismissalReason, setDismissalReason] = React.useState(
    alert.dismissal_reason || ""
  );
  const [confirmed, setConfirmed] = React.useState(false);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  const isDismissal = targetStatus === AlertStatus.DISMISSED;
  const isResolution = targetStatus === AlertStatus.RESOLVED;
  const requiresConfirmation = isDismissal || isResolution;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetStatus) {
      setErrorMessage("Please select a target lifecycle status.");
      return;
    }

    if (isDismissal && !dismissalReason.trim()) {
      setErrorMessage(
        "A documented dismissal reason is mandatory when dismissing a surveillance alert."
      );
      return;
    }

    if (requiresConfirmation && !confirmed) {
      setErrorMessage("Please confirm this operational lifecycle transition.");
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const payload: AlertStatusUpdateRequest = {
        status: targetStatus,
        investigation_notes: investigationNotes.trim() || undefined,
        dismissal_reason: isDismissal ? dismissalReason.trim() : undefined,
      };

      const updated = await apiClient.patch<SurveillanceAlert>(
        `/alerts/${alert.id}/status`,
        payload
      );

      onOpenChange(false);
      onSuccess?.(updated);
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setErrorMessage(
          typeof err.detail === "string"
            ? err.detail
            : `Status transition failed with status ${err.status}`
        );
      } else if (err instanceof Error) {
        setErrorMessage(err.message || "Failed to update alert lifecycle status.");
      } else {
        setErrorMessage("An unexpected error occurred during status transition.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const getStatusLabel = (status: AlertStatus) => {
    switch (status) {
      case AlertStatus.ACKNOWLEDGED:
        return { label: "Acknowledge", icon: Bell, desc: "Acknowledge receipt; surveillance team notified" };
      case AlertStatus.UNDER_INVESTIGATION:
        return { label: "Investigate", icon: Search, desc: "Active epidemiological investigation underway" };
      case AlertStatus.RESOLVED:
        return { label: "Resolve", icon: CheckCircle2, desc: "Investigation concluded; corrective action taken" };
      case AlertStatus.DISMISSED:
        return { label: "Dismiss", icon: XCircle, desc: "Documented non-actionable signal or false anomaly" };
      case AlertStatus.NEW:
        return { label: "New", icon: RotateCcw, desc: "Unacknowledged surveillance alarm" };
      default:
        return { label: status, icon: FileText, desc: "" };
    }
  };

  return (
    <DialogContent className="max-w-xl">
      <DialogHeader>
        <div className="flex items-center gap-2">
          <Bell className="h-5 w-5 text-primary" />
          <DialogTitle className="text-base font-semibold">
            Update Alert Lifecycle Status
          </DialogTitle>
        </div>
        <DialogDescription className="text-xs text-muted-foreground">
          Operational transitions are tracked in the database audit log with user identity and timestamp.
        </DialogDescription>
      </DialogHeader>

      <form onSubmit={handleSubmit} className="space-y-4 pt-1 text-xs">
        {errorMessage && (
          <div className="rounded-md border border-rose-500/40 bg-rose-500/10 p-3 text-rose-600 dark:text-rose-400 text-xs">
            {errorMessage}
          </div>
        )}

        {/* Current State Summary */}
        <div className="rounded-lg border border-border bg-card/40 p-3 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-foreground">Alert Target Stream:</span>
            <Badge variant="outline" className="font-mono text-[11px]">
              Current: {alert.alert_status}
            </Badge>
          </div>
          <div className="grid grid-cols-2 gap-2 text-[11px] text-muted-foreground font-mono">
            <div>Pathogen: {alert.organism?.scientific_name || "Organism"}</div>
            <div>Antibiotic: {alert.antibiotic?.name || "Antibiotic"}</div>
            <div>Signal Month: {alert.alert_month}</div>
            <div>CUSUM Score: {alert.cusum_score.toFixed(2)} (h={alert.decision_threshold.toFixed(1)})</div>
          </div>
        </div>

        {/* Allowed Transition Select */}
        <div className="space-y-2">
          <label className="font-medium text-foreground">
            Target Lifecycle Status <span className="text-rose-500">*</span>
          </label>

          {allowedTransitions.length === 0 ? (
            <p className="text-[11px] text-muted-foreground">
              No transitions are permitted from current status ({alert.alert_status}).
            </p>
          ) : (
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {allowedTransitions.map((status) => {
                const info = getStatusLabel(status);
                const isSelected = targetStatus === status;
                const Icon = info.icon;

                return (
                  <button
                    key={status}
                    type="button"
                    onClick={() => {
                      setTargetStatus(status);
                      setConfirmed(false);
                    }}
                    className={`flex items-start gap-2.5 rounded-lg border p-3 text-left transition-all ${
                      isSelected
                        ? "border-primary bg-primary/10 text-foreground ring-1 ring-primary"
                        : "border-border bg-card/40 text-muted-foreground hover:bg-muted/50"
                    }`}
                  >
                    <Icon className={`h-4 w-4 shrink-0 mt-0.5 ${isSelected ? "text-primary" : "text-muted-foreground"}`} />
                    <div className="space-y-0.5">
                      <div className="font-semibold text-xs text-foreground">{info.label}</div>
                      <div className="text-[10px] text-muted-foreground leading-tight">{info.desc}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Mandatory Dismissal Reason */}
        {isDismissal && (
          <div className="space-y-1.5 rounded-md border border-amber-500/30 bg-amber-500/10 p-3">
            <div className="flex items-center justify-between">
              <label htmlFor="alert-dismissal-reason" className="font-semibold text-amber-800 dark:text-amber-300">
                Documented Dismissal Reason <span className="text-rose-500">* (Mandatory)</span>
              </label>
              <span className="text-[10px] text-muted-foreground font-mono">
                {dismissalReason.trim().length} / 1000 max
              </span>
            </div>
            <textarea
              id="alert-dismissal-reason"
              rows={3}
              maxLength={1000}
              value={dismissalReason}
              onChange={(e) => setDismissalReason(e.target.value)}
              placeholder="State the clinical, methodological, or epidemiological rationale for dismissal (e.g., test disk lot artifact, repeated testing of single patient, or resolved sampling noise)..."
              className="w-full rounded-md border border-amber-500/40 bg-background p-2.5 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-amber-500"
            />
          </div>
        )}

        {/* Optional Investigation Notes */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="alert-investigation-notes" className="font-medium text-foreground">
              Investigation Notes (Optional)
            </label>
            <span className="text-[10px] text-muted-foreground font-mono">
              {investigationNotes.trim().length} / 2000 max
            </span>
          </div>
          <textarea
            id="alert-investigation-notes"
            rows={3}
            maxLength={2000}
            value={investigationNotes}
            onChange={(e) => setInvestigationNotes(e.target.value)}
            placeholder="Record epidemiological observations, laboratory repeat testing results, or containment communications..."
            className="w-full rounded-md border border-input bg-background p-2.5 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
          />
        </div>

        {/* Confirmation Step for Consequential Actions */}
        {requiresConfirmation && (
          <div className="rounded-md border border-border bg-muted/40 p-3 space-y-2">
            <div className="flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500 mt-0.5" />
              <div className="space-y-1">
                <p className="font-semibold text-foreground">
                  Confirmation Required: {isDismissal ? "Alert Dismissal" : "Alert Resolution"}
                </p>
                <p className="text-[11px] text-muted-foreground leading-relaxed">
                  {isDismissal
                    ? "Dismissing an alert removes it from active surveillance monitoring queues. Ensure the documented reason satisfies surveillance auditing standards."
                    : "Resolving an alert indicates that epidemiological review is complete and any required clinical interventions or clarifications have concluded."}
                </p>
              </div>
            </div>

            <label className="flex items-center gap-2 pt-1 cursor-pointer font-medium text-foreground text-xs">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => setConfirmed(e.target.checked)}
                className="rounded border-input text-primary focus:ring-primary h-4 w-4"
              />
              <span>I confirm this operational status transition</span>
            </label>
          </div>
        )}

        <DialogFooter className="pt-2 border-t border-border">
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
            disabled={
              isSubmitting ||
              !targetStatus ||
              (isDismissal && !dismissalReason.trim()) ||
              (requiresConfirmation && !confirmed)
            }
            className="text-xs"
          >
            {isSubmitting ? (
              <>
                <RefreshCw className="h-3.5 w-3.5 mr-1.5 animate-spin" />
                Updating Status...
              </>
            ) : (
              "Update Status"
            )}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  );
}

export function AlertActionDialog({
  alert,
  open,
  onOpenChange,
  onSuccess,
}: AlertActionDialogProps) {
  if (!alert) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      {open && (
        <AlertActionDialogContent
          alert={alert}
          onOpenChange={onOpenChange}
          onSuccess={onSuccess}
        />
      )}
    </Dialog>
  );
}
