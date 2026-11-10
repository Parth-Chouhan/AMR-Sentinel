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
import { Button } from "@/components/ui/button";
import { AlertStatus, SurveillanceAlert } from "@/types/api";
import { useAuth } from "@/providers/auth-provider";
import { canManageAlerts } from "@/lib/auth/rbac";
import {
  Bell,
  CheckCircle2,
  AlertTriangle,
  Info,
  Clock,
  UserCheck,
  Building2,
  FileText,
  ShieldAlert,
} from "lucide-react";

interface AlertDetailDialogProps {
  alert: SurveillanceAlert | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onManageAction?: (alert: SurveillanceAlert) => void;
}

export function AlertDetailDialog({
  alert,
  open,
  onOpenChange,
  onManageAction,
}: AlertDetailDialogProps) {
  const { user } = useAuth();

  if (!alert) return null;

  const canManage = canManageAlerts(user, alert.laboratory_id);

  const orgName = alert.organism?.scientific_name || "Unknown Pathogen";
  const abxName = alert.antibiotic?.name || "Unknown Antibiotic";

  const pObs = (alert.observed_proportion * 100).toFixed(1);
  const p0 = (alert.baseline_probability * 100).toFixed(1);

  const getStatusBadge = (status: AlertStatus) => {
    switch (status) {
      case AlertStatus.NEW:
        return (
          <Badge
            variant="outline"
            className="border-blue-500/30 bg-blue-500/10 text-blue-600 dark:text-blue-400 gap-1 font-mono text-[11px]"
          >
            <Bell className="h-3 w-3" />
            NEW
          </Badge>
        );
      case AlertStatus.ACKNOWLEDGED:
        return (
          <Badge
            variant="outline"
            className="border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400 gap-1 font-mono text-[11px]"
          >
            <Clock className="h-3 w-3" />
            ACKNOWLEDGED
          </Badge>
        );
      case AlertStatus.UNDER_INVESTIGATION:
        return (
          <Badge
            variant="outline"
            className="border-purple-500/30 bg-purple-500/10 text-purple-600 dark:text-purple-400 gap-1 font-mono text-[11px]"
          >
            <ShieldAlert className="h-3 w-3" />
            UNDER INVESTIGATION
          </Badge>
        );
      case AlertStatus.RESOLVED:
        return (
          <Badge
            variant="outline"
            className="border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 gap-1 font-mono text-[11px]"
          >
            <CheckCircle2 className="h-3 w-3" />
            RESOLVED
          </Badge>
        );
      case AlertStatus.DISMISSED:
        return (
          <Badge
            variant="outline"
            className="border-muted-foreground/30 bg-muted/40 text-muted-foreground gap-1 font-mono text-[11px]"
          >
            DISMISSED
          </Badge>
        );
      default:
        return <Badge variant="secondary">{status}</Badge>;
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Bell className="h-5 w-5 text-primary" />
            <DialogTitle className="text-base font-semibold">
              Surveillance Alert Inspection
            </DialogTitle>
          </div>
          <DialogDescription className="text-xs text-muted-foreground">
            Statistical threshold exceedance audit, recorded observations, and lifecycle history.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 pt-1 text-xs">
          {/* Header Card */}
          <div className="flex items-center justify-between rounded-lg border border-border bg-card/40 p-3">
            <div>
              <p className="font-semibold text-foreground text-sm">
                {orgName} <span className="text-muted-foreground font-normal">/ {abxName}</span>
              </p>
              <div className="flex items-center gap-2 mt-0.5 text-[11px] text-muted-foreground font-mono">
                <span>Alert ID: {alert.id}</span>
                <span>&bull;</span>
                <span>Signal Month: {alert.alert_month}</span>
              </div>
            </div>
            <div>{getStatusBadge(alert.alert_status)}</div>
          </div>

          {/* Scientific Safeguard Alert */}
          <div className="rounded-lg border border-border bg-muted/40 p-3 space-y-1">
            <div className="flex items-center gap-1.5 font-medium text-foreground">
              <Info className="h-4 w-4 text-primary shrink-0" />
              <span>Epidemiological Signal Interpretation</span>
            </div>
            <p className="text-[11px] text-muted-foreground leading-relaxed">
              This surveillance alert indicates that cumulative binomial log-likelihood scores exceeded decision cutoff (S_t &ge; {alert.decision_threshold.toFixed(1)}) relative to calibrated historical baseline ({p0}%). An alert represents a sequential statistical anomaly requiring audit, not confirmation of an outbreak or clonal transmission.
            </p>
          </div>

          {/* Statistical Evidence Grid */}
          <div className="rounded-lg border border-border bg-card/60 p-3 space-y-2">
            <span className="font-semibold text-foreground text-xs">Statistical Evidence & Detection Metrics</span>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 font-mono text-[11px]">
              <div className="rounded border border-border/80 p-2 bg-background/50">
                <span className="text-muted-foreground text-[10px]">CUSUM Score (S_t)</span>
                <p className="text-sm font-semibold text-rose-600 dark:text-rose-400 mt-0.5">
                  {alert.cusum_score.toFixed(3)}
                </p>
                <span className="text-[10px] text-muted-foreground">h = {alert.decision_threshold.toFixed(1)}</span>
              </div>

              <div className="rounded border border-border/80 p-2 bg-background/50">
                <span className="text-muted-foreground text-[10px]">Observed Resistance</span>
                <p className="text-sm font-semibold text-foreground mt-0.5">
                  {pObs}%
                </p>
                <span className="text-[10px] text-muted-foreground">{alert.observed_n_resistant} / {alert.observed_n_tested} tested</span>
              </div>

              <div className="rounded border border-border/80 p-2 bg-background/50">
                <span className="text-muted-foreground text-[10px]">Baseline Probability</span>
                <p className="text-sm font-semibold text-foreground mt-0.5">
                  {p0}%
                </p>
                <span className="text-[10px] text-muted-foreground">Historical p₀</span>
              </div>

              <div className="rounded border border-border/80 p-2 bg-background/50">
                <span className="text-muted-foreground text-[10px]">Target Shift (δ)</span>
                <p className="text-sm font-semibold text-foreground mt-0.5">
                  +{((alert.delta_parameter || 0.10) * 100).toFixed(0)}%
                </p>
                <span className="text-[10px] text-muted-foreground">δ = {alert.delta_parameter || 0.10}</span>
              </div>
            </div>
          </div>

          {/* Context & Provenance */}
          <div className="rounded-lg border border-border bg-card/40 p-3 space-y-2">
            <span className="font-semibold text-foreground text-xs">Facility & Stream Provenance</span>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 font-mono text-[11px]">
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <Building2 className="h-3.5 w-3.5 shrink-0 text-foreground" />
                <span>Facility: {alert.laboratory?.name || alert.laboratory_id}</span>
              </div>
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <FileText className="h-3.5 w-3.5 shrink-0 text-foreground" />
                <span className="truncate" title={alert.detection_run_id}>
                  Run: {alert.detection_run_id}
                </span>
              </div>
            </div>
          </div>

          {/* Documented Notes / Dismissal Reason */}
          {(alert.investigation_notes || alert.dismissal_reason) && (
            <div className="space-y-2">
              {alert.dismissal_reason && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 space-y-1">
                  <div className="flex items-center gap-1.5 font-semibold text-amber-800 dark:text-amber-300">
                    <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                    <span>Documented Dismissal Reason</span>
                  </div>
                  <p className="text-[11px] text-muted-foreground leading-relaxed pl-5">
                    {alert.dismissal_reason}
                  </p>
                </div>
              )}

              {alert.investigation_notes && (
                <div className="rounded-lg border border-border bg-card/60 p-3 space-y-1">
                  <span className="font-semibold text-foreground text-xs">Investigation Notes</span>
                  <p className="text-[11px] text-muted-foreground leading-relaxed whitespace-pre-wrap">
                    {alert.investigation_notes}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Audit Information */}
          <div className="rounded-lg border border-border bg-muted/30 p-3 space-y-2">
            <div className="flex items-center gap-1.5 font-semibold text-foreground text-xs">
              <UserCheck className="h-3.5 w-3.5 text-muted-foreground" />
              <span>Lifecycle Audit Trail</span>
            </div>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 font-mono text-[11px]">
              <div>
                <span className="text-muted-foreground">Acknowledged:</span>{" "}
                <span className="text-foreground">
                  {alert.acknowledged_at
                    ? new Date(alert.acknowledged_at).toLocaleString()
                    : "Pending"}
                </span>
                {alert.acknowledged_by_user_id && (
                  <span className="block text-[10px] text-muted-foreground truncate">
                    Actor: {alert.acknowledged_by_user_id}
                  </span>
                )}
              </div>

              <div>
                <span className="text-muted-foreground">Resolution / Dismissal:</span>{" "}
                <span className="text-foreground">
                  {alert.resolved_at
                    ? new Date(alert.resolved_at).toLocaleString()
                    : "Open"}
                </span>
                {alert.resolved_by_user_id && (
                  <span className="block text-[10px] text-muted-foreground truncate">
                    Actor: {alert.resolved_by_user_id}
                  </span>
                )}
              </div>

              <div>
                <span className="text-muted-foreground">Signal Created:</span>{" "}
                <span className="text-foreground font-mono">
                  {new Date(alert.created_at).toLocaleString()}
                </span>
              </div>

              <div>
                <span className="text-muted-foreground">Last Updated:</span>{" "}
                <span className="text-foreground font-mono">
                  {new Date(alert.updated_at).toLocaleString()}
                </span>
              </div>
            </div>

            <p className="text-[10px] text-muted-foreground italic pt-1 border-t border-border/60">
              Audit Capability Note: The backend records the latest user ID and timestamp for acknowledgment and resolution/dismissal. Intermediate transitions are preserved via immutable database timestamps.
            </p>
          </div>

          {/* Action Footer */}
          <div className="flex items-center justify-between pt-2 border-t border-border">
            <div>
              {canManage && (
                <Button
                  size="sm"
                  onClick={() => {
                    onOpenChange(false);
                    onManageAction?.(alert);
                  }}
                  className="text-xs"
                >
                  <Bell className="h-3.5 w-3.5 mr-1.5" />
                  Update Lifecycle Status
                </Button>
              )}
            </div>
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
      </DialogContent>
    </Dialog>
  );
}
