"use client";

import * as React from "react";
import {
  Filter,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  Eye,
  Bell,
  Clock,
  CheckCircle2,
  ShieldAlert,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { canManageAlerts } from "@/lib/auth/rbac";
import { useSurveillanceAlerts, useOrganisms, useAntibiotics } from "@/lib/api/queries";
import { AlertStatus, SurveillanceAlert } from "@/types/api";

interface AlertListProps {
  laboratoryId: string | null;
  onInspect: (alert: SurveillanceAlert) => void;
  onManage: (alert: SurveillanceAlert) => void;
}

export function AlertList({
  laboratoryId,
  onInspect,
  onManage,
}: AlertListProps) {
  const { user } = useAuth();
  const canManage = canManageAlerts(user, laboratoryId || undefined);

  const [alertStatus, setAlertStatus] = React.useState<string>("");
  const [organismId, setOrganismId] = React.useState<string>("");
  const [antibioticId, setAntibioticId] = React.useState<string>("");
  const [page, setPage] = React.useState(0);
  const limit = 50;

  const organismsQuery = useOrganisms();
  const antibioticsQuery = useAntibiotics();

  const alertsQuery = useSurveillanceAlerts({
    laboratoryId,
    alertStatus: alertStatus || undefined,
    organismId: organismId || undefined,
    antibioticId: antibioticId || undefined,
    limit,
    offset: page * limit,
  });

  const alerts = alertsQuery.data || [];

  const handleResetFilters = () => {
    setAlertStatus("");
    setOrganismId("");
    setAntibioticId("");
    setPage(0);
  };

  const getStatusBadge = (status: AlertStatus) => {
    switch (status) {
      case AlertStatus.NEW:
        return (
          <Badge
            variant="outline"
            className="border-blue-500/30 bg-blue-500/10 text-blue-600 dark:text-blue-400 gap-1 font-mono text-[10px]"
          >
            <Bell className="h-2.5 w-2.5" />
            NEW
          </Badge>
        );
      case AlertStatus.ACKNOWLEDGED:
        return (
          <Badge
            variant="outline"
            className="border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400 gap-1 font-mono text-[10px]"
          >
            <Clock className="h-2.5 w-2.5" />
            ACKNOWLEDGED
          </Badge>
        );
      case AlertStatus.UNDER_INVESTIGATION:
        return (
          <Badge
            variant="outline"
            className="border-purple-500/30 bg-purple-500/10 text-purple-600 dark:text-purple-400 gap-1 font-mono text-[10px]"
          >
            <ShieldAlert className="h-2.5 w-2.5" />
            INVESTIGATING
          </Badge>
        );
      case AlertStatus.RESOLVED:
        return (
          <Badge
            variant="outline"
            className="border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 gap-1 font-mono text-[10px]"
          >
            <CheckCircle2 className="h-2.5 w-2.5" />
            RESOLVED
          </Badge>
        );
      case AlertStatus.DISMISSED:
        return (
          <Badge
            variant="outline"
            className="border-muted-foreground/30 bg-muted/40 text-muted-foreground gap-1 font-mono text-[10px]"
          >
            DISMISSED
          </Badge>
        );
      default:
        return <Badge variant="secondary">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-4">
      {/* Filters Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-primary" />
              <CardTitle className="text-sm font-semibold">Filter Surveillance Alerts</CardTitle>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleResetFilters}
              className="text-xs h-7 text-muted-foreground hover:text-foreground"
            >
              <RotateCcw className="h-3 w-3 mr-1" />
              Reset Filters
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {/* Status Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-alert-status" className="text-xs font-medium text-foreground">
                Lifecycle Status
              </label>
              <select
                id="filter-alert-status"
                value={alertStatus}
                onChange={(e) => {
                  setAlertStatus(e.target.value);
                  setPage(0);
                }}
                className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">All Lifecycle Statuses</option>
                <option value="NEW">NEW (Unacknowledged)</option>
                <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
                <option value="UNDER_INVESTIGATION">UNDER INVESTIGATION</option>
                <option value="RESOLVED">RESOLVED</option>
                <option value="DISMISSED">DISMISSED</option>
              </select>
            </div>

            {/* Organism Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-alert-organism" className="text-xs font-medium text-foreground">
                Pathogen / Organism
              </label>
              <select
                id="filter-alert-organism"
                value={organismId}
                onChange={(e) => {
                  setOrganismId(e.target.value);
                  setPage(0);
                }}
                className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">All Organisms</option>
                {organismsQuery.data?.map((org) => (
                  <option key={org.id} value={org.id}>
                    {org.scientific_name} ({org.organism_group})
                  </option>
                ))}
              </select>
            </div>

            {/* Antibiotic Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-alert-antibiotic" className="text-xs font-medium text-foreground">
                Antimicrobial Agent
              </label>
              <select
                id="filter-alert-antibiotic"
                value={antibioticId}
                onChange={(e) => {
                  setAntibioticId(e.target.value);
                  setPage(0);
                }}
                className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">All Antibiotics</option>
                {antibioticsQuery.data?.map((abx) => (
                  <option key={abx.id} value={abx.id}>
                    {abx.name} ({abx.code})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Alerts Table Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-sm font-semibold">Actionable Surveillance Alerts</CardTitle>
              <CardDescription className="text-xs">
                Sequential threshold exceedances ($S_t \ge h$) flagged across prospective monitoring windows.
              </CardDescription>
            </div>
            <Badge variant="outline" className="font-mono text-xs">
              Count: {alerts.length}
            </Badge>
          </div>
        </CardHeader>
        <CardContent>
          {alertsQuery.isLoading ? (
            <div className="space-y-2 py-8 text-center text-xs text-muted-foreground">
              <div className="animate-spin inline-block h-5 w-5 border-2 border-primary border-t-transparent rounded-full mb-2" />
              <p>Loading surveillance alerts...</p>
            </div>
          ) : alerts.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted-foreground">
              <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-500/50 mb-2" />
              <p className="font-medium text-foreground">No surveillance alerts found</p>
              <p className="mt-1">
                {laboratoryId
                  ? "All monitored streams are operating within baseline parameters for the selected filters."
                  : "Please select an active laboratory facility to view surveillance alerts."}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left font-medium text-muted-foreground">
                    <th className="py-2.5 px-3">Signal Month</th>
                    <th className="py-2.5 px-3">Pathogen & Antimicrobial</th>
                    <th className="py-2.5 px-3 text-right">CUSUM Score (S_t)</th>
                    <th className="py-2.5 px-3 text-right">Threshold (h)</th>
                    <th className="py-2.5 px-3 text-right">Observed vs Base</th>
                    <th className="py-2.5 px-3 text-center">Status</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {alerts.map((alert) => {
                    const orgName = alert.organism?.scientific_name || "Unknown Pathogen";
                    const abxName = alert.antibiotic?.name || "Unknown Antibiotic";
                    const pObs = (alert.observed_proportion * 100).toFixed(1);
                    const p0 = (alert.baseline_probability * 100).toFixed(1);

                    return (
                      <tr key={alert.id} className="hover:bg-muted/30 transition-colors">
                        <td className="py-2.5 px-3 font-mono font-medium text-foreground">
                          {alert.alert_month}
                          <div className="text-[10px] text-muted-foreground font-mono truncate" title={alert.id}>
                            ID: {alert.id.slice(0, 8)}...
                          </div>
                        </td>
                        <td className="py-2.5 px-3">
                          <div className="font-medium text-foreground">{orgName}</div>
                          <div className="text-[11px] text-muted-foreground">{abxName}</div>
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono font-semibold text-rose-600 dark:text-rose-400">
                          {alert.cusum_score.toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono text-muted-foreground">
                          {alert.decision_threshold.toFixed(1)}
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono text-[11px]">
                          <div>
                            <span className="font-semibold text-foreground">{pObs}%</span>
                            <span className="text-muted-foreground text-[10px]"> (base {p0}%)</span>
                          </div>
                          <div className="text-[10px] text-muted-foreground">
                            {alert.observed_n_resistant} / {alert.observed_n_tested} tested
                          </div>
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          {getStatusBadge(alert.alert_status)}
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            <Button
                              variant="outline"
                              size="sm"
                              className="h-7 px-2 text-xs"
                              onClick={() => onInspect(alert)}
                              title="Inspect Alert Details"
                            >
                              <Eye className="h-3.5 w-3.5 mr-1" />
                              Inspect
                            </Button>

                            {canManage && (
                              <Button
                                variant="outline"
                                size="sm"
                                className="h-7 px-2 text-xs"
                                onClick={() => onManage(alert)}
                                title="Update Status"
                              >
                                <Bell className="h-3.5 w-3.5 mr-1 text-primary" />
                                Action
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination Controls */}
          <div className="mt-4 flex items-center justify-between border-t border-border pt-3 text-xs text-muted-foreground">
            <div>
              Page {page + 1} &bull; Showing up to {limit} alerts per page
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0 || alertsQuery.isLoading}
                className="h-7 px-2 text-xs"
              >
                <ChevronLeft className="h-3 w-3 mr-1" />
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => p + 1)}
                disabled={alerts.length < limit || alertsQuery.isLoading}
                className="h-7 px-2 text-xs"
              >
                Next
                <ChevronRight className="h-3 w-3 ml-1" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
