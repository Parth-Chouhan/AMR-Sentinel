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
import { DetectionRun, SurveillanceAlert } from "@/types/api";
import { apiClient } from "@/lib/api/client";
import { useQuery } from "@tanstack/react-query";
import { Activity, CheckCircle2, Lock, Info, Bell, BarChart2 } from "lucide-react";

interface DetectionDetailDialogProps {
  run: DetectionRun | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function DetectionDetailDialog({
  run,
  open,
  onOpenChange,
}: DetectionDetailDialogProps) {
  const alertsQuery = useQuery<SurveillanceAlert[]>({
    queryKey: ["detection-run-alerts", run?.laboratory_id, run?.id],
    queryFn: async () => {
      if (!run) return [];
      const allAlerts = await apiClient.get<SurveillanceAlert[]>("/alerts", {
        laboratory_id: run.laboratory_id,
        limit: 200,
      });
      return allAlerts.filter((a) => a.detection_run_id === run.id);
    },
    enabled: Boolean(open && run),
    staleTime: 30 * 1000,
  });

  const alerts = alertsQuery.data || [];
  const isLoadingAlerts = alertsQuery.isLoading;

  if (!run) return null;

  const orgName = run.organism?.scientific_name || "Unknown Pathogen";
  const abxName = run.antibiotic?.name || "Unknown Antibiotic";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-primary" />
            <DialogTitle className="text-base font-semibold">
              CUSUM Surveillance Run Audit
            </DialogTitle>
          </div>
          <DialogDescription className="text-xs text-muted-foreground">
            Prospective binomial sequential change-detection results, threshold exceedances, and trajectory audit.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 pt-1 text-xs">
          {/* Run Header Info */}
          <div className="flex items-center justify-between rounded-lg border border-border bg-card/40 p-3">
            <div>
              <p className="font-semibold text-foreground text-sm">
                {orgName} <span className="text-muted-foreground font-normal">/ {abxName}</span>
              </p>
              <p className="text-[11px] text-muted-foreground font-mono mt-0.5">
                Run ID: {run.id}
              </p>
            </div>
            <div className="text-right">
              <Badge
                variant="outline"
                className={
                  run.run_status === "COMPLETED"
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
                    : "border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400"
                }
              >
                {run.run_status}
              </Badge>
              <p className="text-[10px] text-muted-foreground font-mono mt-1">
                {new Date(run.executed_at).toLocaleString()}
              </p>
            </div>
          </div>

          {/* Key Metrics Grid */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded border border-border p-2 bg-muted/20">
              <span className="text-[11px] text-muted-foreground">Monitored Window</span>
              <p className="font-mono font-medium text-foreground mt-0.5">
                {run.monitoring_start_month} → {run.monitoring_end_month}
              </p>
            </div>

            <div className="rounded border border-border p-2 bg-muted/20">
              <span className="text-[11px] text-muted-foreground">Scored Months</span>
              <p className="font-mono font-medium text-foreground mt-0.5">
                {run.scored_months_count} months
              </p>
            </div>

            <div className="rounded border border-border p-2 bg-muted/20">
              <span className="text-[11px] text-muted-foreground">Alerts Triggered</span>
              <p
                className={`font-mono font-medium mt-0.5 ${
                  run.total_alerts_count > 0
                    ? "text-rose-600 dark:text-rose-400 font-bold"
                    : "text-emerald-600 dark:text-emerald-400"
                }`}
              >
                {run.total_alerts_count} alerts
              </p>
            </div>

            <div className="rounded border border-border p-2 bg-muted/20">
              <span className="text-[11px] text-muted-foreground">Reference Baseline</span>
              <p className="font-mono text-[11px] text-foreground mt-0.5 truncate" title={run.baseline_assessment_id}>
                {run.baseline_assessment_id.slice(0, 8)}...
              </p>
            </div>
          </div>

          {/* Frozen Surveillance Engine Parameters */}
          <div className="rounded-lg border border-border bg-card/60 p-3 space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
              <Lock className="h-3.5 w-3.5 text-muted-foreground" />
              Engine Configuration & Detection Parameters
            </div>
            <div className="grid grid-cols-3 gap-2 font-mono text-[11px]">
              <div>
                <span className="text-muted-foreground">Detector:</span>{" "}
                <span className="font-medium text-foreground">{run.detector_name}</span>
              </div>
              <div>
                <span className="text-muted-foreground">Shift (δ):</span>{" "}
                <span className="font-medium text-foreground">{run.delta_parameter} (+10%)</span>
              </div>
              <div>
                <span className="text-muted-foreground">Threshold (h):</span>{" "}
                <span className="font-medium text-foreground">{run.h_threshold_parameter}</span>
              </div>
            </div>
          </div>

          {/* CUSUM Trajectory & Time-Series Audit Notice */}
          <div className="rounded-lg border border-border bg-muted/30 p-3.5 space-y-2">
            <div className="flex items-center gap-2">
              <BarChart2 className="h-4 w-4 text-primary" />
              <span className="font-semibold text-foreground text-xs">
                CUSUM Cumulative Score Trajectory Audit
              </span>
            </div>

            <div className="rounded border border-border/80 bg-background/80 p-2.5 space-y-1.5">
              <div className="flex items-start gap-1.5 text-amber-600 dark:text-amber-400 font-medium">
                <Info className="h-4 w-4 shrink-0 mt-0.5" />
                <p>Data Capability Notice: Discrete Alert Exceedances Stored</p>
              </div>
              <p className="text-[11px] text-muted-foreground leading-relaxed">
                The prospective CUSUM surveillance engine computes continuous cumulative log-likelihood scores (S_t) across each prospective month. Non-alert intermediate monthly scores (where S_t &lt; h) are evaluated sequentially in-memory but are not currently persisted or serialized in the database by <code className="font-mono text-[10px] bg-muted px-1 py-0.5 rounded">DetectionRunResponse</code>. Individual threshold alarms (S_t &ge; h) are recorded in full as actionable surveillance events.
              </p>
              <p className="text-[11px] text-muted-foreground italic">
                In strict adherence to clinical research data integrity principles, non-exceedance trajectory points are NOT synthetically interpolated or fabricated.
              </p>
            </div>
          </div>

          {/* Triggered Alarms / Exceedances */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 font-semibold text-foreground">
                <Bell className="h-4 w-4 text-rose-500" />
                Threshold Exceedance Alerts (S_t ≥ {run.h_threshold_parameter})
              </div>
              <Badge variant="outline" className="font-mono text-[11px]">
                {alerts.length} Event{alerts.length === 1 ? "" : "s"}
              </Badge>
            </div>

            {isLoadingAlerts ? (
              <div className="py-4 text-center text-xs text-muted-foreground">
                <div className="animate-spin inline-block h-4 w-4 border-2 border-primary border-t-transparent rounded-full mb-1" />
                <p>Loading alert event logs...</p>
              </div>
            ) : alerts.length === 0 ? (
              <div className="rounded-md border border-dashed border-border p-4 text-center text-xs text-muted-foreground">
                <CheckCircle2 className="mx-auto h-5 w-5 text-emerald-500/70 mb-1" />
                <p className="font-medium text-foreground">No Decision Threshold Exceedances</p>
                <p className="mt-0.5 text-[11px]">
                  All evaluated monthly cumulative sums remained strictly below decision threshold h = {run.h_threshold_parameter}.
                </p>
              </div>
            ) : (
              <div className="rounded-md border border-border overflow-hidden">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-border bg-muted/40 text-left font-medium text-muted-foreground">
                      <th className="py-2 px-3">Alert Month</th>
                      <th className="py-2 px-3 text-right">CUSUM Score (S_t)</th>
                      <th className="py-2 px-3 text-right">Threshold (h)</th>
                      <th className="py-2 px-3 text-right">Observed Resistance</th>
                      <th className="py-2 px-3 text-center">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {alerts.map((alert) => {
                      const obsPct = (alert.observed_proportion * 100).toFixed(1);
                      return (
                        <tr key={alert.id} className="hover:bg-muted/30">
                          <td className="py-2 px-3 font-mono font-medium text-foreground">
                            {alert.alert_month}
                          </td>
                          <td className="py-2 px-3 text-right font-mono font-semibold text-rose-600 dark:text-rose-400">
                            {alert.cusum_score.toFixed(3)}
                          </td>
                          <td className="py-2 px-3 text-right font-mono text-muted-foreground">
                            {alert.decision_threshold.toFixed(1)}
                          </td>
                          <td className="py-2 px-3 text-right font-mono">
                            {obsPct}% ({alert.observed_n_resistant}/{alert.observed_n_tested})
                          </td>
                          <td className="py-2 px-3 text-center">
                            <Badge variant="outline" className="text-[10px]">
                              {alert.alert_status}
                            </Badge>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="flex justify-end pt-2 border-t border-border">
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
