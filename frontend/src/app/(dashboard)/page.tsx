"use client";

import * as React from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  ExternalLink,
  Eye,
  Info,
  RefreshCw,
  Server,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { useAuth } from "@/providers/auth-provider";
import {
  useHealthCheck,
  useLaboratories,
  useSurveillanceAlerts,
  useBaselineAssessments,
  useDetectionRuns,
} from "@/lib/api/queries";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { BaselineChart } from "@/components/dashboard/baseline-chart";
import { AlertChart } from "@/components/dashboard/alert-chart";
import { AlertDetailDialog } from "@/components/alerts/alert-detail-dialog";
import { AlertStatus, BaselineEligibilityStatus, SurveillanceAlert } from "@/types/api";

export default function DashboardOverviewPage() {
  const queryClient = useQueryClient();
  const { user } = useAuth();

  // 1. Data queries
  const healthQuery = useHealthCheck();
  const labsQuery = useLaboratories();

  // Facility selection
  const laboratories = React.useMemo(() => labsQuery.data || [], [labsQuery.data]);
  const [selectedLabId, setSelectedLabId] = React.useState<string | null>(null);

  // Alert detail dialog state
  const [inspectAlert, setInspectAlert] = React.useState<SurveillanceAlert | null>(null);
  const [inspectOpen, setInspectOpen] = React.useState(false);

  // Derive effective active lab ID without effect cascades
  const activeLabId = React.useMemo(() => {
    if (selectedLabId && laboratories.some((l) => l.id === selectedLabId)) {
      return selectedLabId;
    }
    const userAssignedLab = user?.memberships?.[0]?.laboratory_id;
    const matched = laboratories.find((l) => l.id === userAssignedLab);
    return matched ? matched.id : laboratories[0]?.id || null;
  }, [selectedLabId, laboratories, user]);

  const selectedLab = React.useMemo(
    () => laboratories.find((l) => l.id === activeLabId) || null,
    [laboratories, activeLabId]
  );

  // 2. Scoped surveillance queries
  const alertsQuery = useSurveillanceAlerts(activeLabId);
  const baselinesQuery = useBaselineAssessments(activeLabId);
  const runsQuery = useDetectionRuns(activeLabId);

  // Refresh handler
  const [isRefreshing, setIsRefreshing] = React.useState(false);
  const handleRefresh = async () => {
    setIsRefreshing(true);
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["health"] }),
      queryClient.invalidateQueries({ queryKey: ["laboratories"] }),
      activeLabId ? queryClient.invalidateQueries({ queryKey: ["alerts", activeLabId] }) : Promise.resolve(),
      activeLabId ? queryClient.invalidateQueries({ queryKey: ["baselines", activeLabId] }) : Promise.resolve(),
      activeLabId ? queryClient.invalidateQueries({ queryKey: ["detection-runs", activeLabId] }) : Promise.resolve(),
    ]);
    setIsRefreshing(false);
  };

  // 3. Computed metrics
  const alerts = alertsQuery.data || [];
  const baselines = baselinesQuery.data || [];
  const runs = runsQuery.data || [];

  const newAlertsCount = alerts.filter((a) => a.alert_status === AlertStatus.NEW).length;
  const ackAlertsCount = alerts.filter((a) => a.alert_status === AlertStatus.ACKNOWLEDGED).length;
  const investAlertsCount = alerts.filter((a) => a.alert_status === AlertStatus.UNDER_INVESTIGATION).length;
  const resolvedAlertsCount = alerts.filter((a) => a.alert_status === AlertStatus.RESOLVED).length;
  const activeAlertsCount = newAlertsCount + ackAlertsCount + investAlertsCount;

  const acceptedBaselines = baselines.filter((b) => b.integrity_status === BaselineEligibilityStatus.ACCEPTED).length;
  const reviewBaselines = baselines.filter((b) => b.integrity_status === BaselineEligibilityStatus.REVIEW).length;
  const rejectedBaselines = baselines.filter((b) => b.integrity_status === BaselineEligibilityStatus.REJECTED).length;

  const isApiHealthy = healthQuery.data?.status === "healthy" && healthQuery.data?.database === "connected";

  return (
    <div className="space-y-8">
      {/* A. Welcome & Context Header */}
      <div className="flex flex-col gap-4 border-b border-border pb-6 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-foreground md:text-2xl">
              Surveillance Dashboard
            </h2>
            <Badge variant="secondary" className="font-mono text-[10px]">
              {user?.role || "ANALYST"}
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            Welcome back, <span className="font-semibold text-foreground">{user?.full_name || "Investigator"}</span>.
            {selectedLab ? (
              <> Monitoring active facility: <span className="font-semibold text-foreground">{selectedLab.name} ({selectedLab.lab_code})</span>.</>
            ) : (
              " Initializing facility context..."
            )}
          </p>
        </div>

        {/* Facility Selector & Refresh Action */}
        <div className="flex flex-wrap items-center gap-3">
          {laboratories.length > 1 && (
            <div className="flex items-center gap-2">
              <label htmlFor="facility-select" className="text-xs font-medium text-muted-foreground">
                Facility:
              </label>
              <select
                id="facility-select"
                value={activeLabId || ""}
                onChange={(e) => setSelectedLabId(e.target.value)}
                className="h-8 rounded-md border border-input bg-background px-2 py-1 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                {laboratories.map((lab) => (
                  <option key={lab.id} value={lab.id}>
                    {lab.lab_code} — {lab.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <Button
            variant="outline"
            size="sm"
            onClick={handleRefresh}
            disabled={isRefreshing}
            className="h-8 gap-1.5 text-xs"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin text-primary" : ""}`} />
            Refresh
          </Button>
        </div>
      </div>

      {/* B. Platform Health Status Banner */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className="border-border">
          <CardHeader className="p-4 pb-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted-foreground">API Readiness</span>
              <Server className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {healthQuery.isLoading ? (
              <Skeleton className="h-6 w-20" />
            ) : isApiHealthy ? (
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                <span className="text-sm font-semibold text-emerald-600 dark:text-emerald-400">
                  Online (v{healthQuery.data?.version})
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-rose-500" />
                <span className="text-sm font-semibold text-rose-600 dark:text-rose-400">
                  Degraded / Offline
                </span>
              </div>
            )}
            <p className="mt-1 text-[11px] text-muted-foreground font-mono">
              Database: {healthQuery.data?.database || "probing..."}
            </p>
          </CardContent>
        </Card>

        <Card className="border-border">
          <CardHeader className="p-4 pb-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted-foreground">Statistical Engine</span>
              <Activity className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              <span className="text-sm font-semibold text-foreground">Verified</span>
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Sequential CUSUM + Baseline Filter
            </p>
          </CardContent>
        </Card>

        <Card className="border-border">
          <CardHeader className="p-4 pb-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted-foreground">Tenant Organization</span>
              <Building2 className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <span className="text-sm font-semibold text-foreground font-mono">
              {user?.organization_id ? `${user.organization_id.slice(0, 8)}...` : "Global"}
            </span>
            <p className="mt-1 text-[11px] text-muted-foreground">
              {laboratories.length} Registered Facilit{laboratories.length === 1 ? "y" : "ies"}
            </p>
          </CardContent>
        </Card>

        <Card className="border-border">
          <CardHeader className="p-4 pb-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted-foreground">Active Surveillance Target</span>
              <TrendingUp className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <span className="text-sm font-semibold text-foreground">
              {selectedLab ? selectedLab.lab_code : "None Selected"}
            </span>
            <p className="mt-1 text-[11px] text-muted-foreground truncate">
              {selectedLab ? `${selectedLab.facility_type} • ${selectedLab.city || selectedLab.country}` : "Awaiting Lab"}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* C. Surveillance Overview KPI Metrics */}
      <div className="grid gap-4 md:grid-cols-4">
        {/* Active Alerts KPI */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <span className="text-xs font-medium text-muted-foreground">Active Early-Warning Alerts</span>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {alertsQuery.isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : alertsQuery.isError ? (
              <div className="flex items-center gap-1.5 text-xs text-rose-600">
                <AlertCircle className="h-3.5 w-3.5" />
                <span>Error retrieving</span>
              </div>
            ) : (
              <div className="flex items-baseline gap-2">
                <span className={`text-2xl font-bold font-mono ${activeAlertsCount > 0 ? "text-rose-600 dark:text-rose-400" : "text-foreground"}`}>
                  {activeAlertsCount}
                </span>
                <span className="text-xs text-muted-foreground">
                  ({newAlertsCount} unacknowledged)
                </span>
              </div>
            )}
            <p className="mt-1 text-[11px] text-muted-foreground">
              Exceedance over decision threshold (h)
            </p>
          </CardContent>
        </Card>

        {/* Validated Baselines KPI */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <span className="text-xs font-medium text-muted-foreground">Qualified Baselines</span>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {baselinesQuery.isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : baselinesQuery.isError ? (
              <div className="flex items-center gap-1.5 text-xs text-rose-600">
                <AlertCircle className="h-3.5 w-3.5" />
                <span>Error retrieving</span>
              </div>
            ) : (
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold text-foreground font-mono">
                  {acceptedBaselines}
                </span>
                <span className="text-xs text-muted-foreground">
                  / {baselines.length} assessed
                </span>
              </div>
            )}
            <p className="mt-1 text-[11px] text-muted-foreground">
              Stable Phase I calibration (&ge;6 mos)
            </p>
          </CardContent>
        </Card>

        {/* Flagged Review Baselines KPI */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <span className="text-xs font-medium text-muted-foreground">Baselines Under Review</span>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {baselinesQuery.isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : baselinesQuery.isError ? (
              <div className="flex items-center gap-1.5 text-xs text-rose-600">
                <AlertCircle className="h-3.5 w-3.5" />
                <span>Error retrieving</span>
              </div>
            ) : (
              <div className="flex items-baseline gap-2">
                <span className={`text-2xl font-bold font-mono ${reviewBaselines > 0 ? "text-amber-600 dark:text-amber-400" : "text-foreground"}`}>
                  {reviewBaselines}
                </span>
                <span className="text-xs text-muted-foreground">
                  require approval
                </span>
              </div>
            )}
            <p className="mt-1 text-[11px] text-muted-foreground">
              Trend / changepoint flagged
            </p>
          </CardContent>
        </Card>

        {/* Detection Runs KPI */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <span className="text-xs font-medium text-muted-foreground">CUSUM Surveillance Runs</span>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {runsQuery.isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : runsQuery.isError ? (
              <div className="flex items-center gap-1.5 text-xs text-rose-600">
                <AlertCircle className="h-3.5 w-3.5" />
                <span>Error retrieving</span>
              </div>
            ) : (
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold text-foreground font-mono">
                  {runs.length}
                </span>
                <span className="text-xs text-muted-foreground">
                  monitored streams
                </span>
              </div>
            )}
            <p className="mt-1 text-[11px] text-muted-foreground">
              Prospective sequential detections
            </p>
          </CardContent>
        </Card>
      </div>

      {/* D. Visual Analytics & Distributions */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Baseline Status Distribution */}
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm font-semibold">Baseline Integrity Distribution</CardTitle>
                <CardDescription className="text-xs">
                  Historical screening outcome across pathogen-antibiotic pairs
                </CardDescription>
              </div>
              <Button variant="ghost" size="sm" asChild className="text-xs h-7 gap-1">
                <Link href="/baselines">
                  Manage
                  <ExternalLink className="h-3 w-3" />
                </Link>
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {baselinesQuery.isLoading ? (
              <div className="flex h-44 items-center justify-center">
                <Skeleton className="h-36 w-36 rounded-full" />
              </div>
            ) : baselinesQuery.isError ? (
              <div className="flex h-44 flex-col items-center justify-center gap-2 text-center text-xs text-rose-600">
                <AlertCircle className="h-5 w-5" />
                <p>Failed to load baseline metrics</p>
                <Button variant="outline" size="sm" onClick={() => baselinesQuery.refetch()} className="text-xs h-7">
                  Retry
                </Button>
              </div>
            ) : (
              <BaselineChart
                accepted={acceptedBaselines}
                review={reviewBaselines}
                rejected={rejectedBaselines}
              />
            )}
            {reviewBaselines > 0 && (
              <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-[11px] text-amber-800 dark:text-amber-300">
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>
                  <strong>{reviewBaselines} baseline{reviewBaselines > 1 ? "s" : ""} in REVIEW</strong>: CUSUM surveillance is halted for these pairs until an authorized Epidemiologist or Director records an auditable override.
                </span>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Alert Lifecycle Status Distribution */}
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm font-semibold">Alert Lifecycle Breakdown</CardTitle>
                <CardDescription className="text-xs">
                  Status transitions of early-warning surveillance alarms
                </CardDescription>
              </div>
              <Button variant="ghost" size="sm" asChild className="text-xs h-7 gap-1">
                <Link href="/alerts">
                  Manage
                  <ExternalLink className="h-3 w-3" />
                </Link>
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {alertsQuery.isLoading ? (
              <div className="flex h-44 items-center justify-center">
                <Skeleton className="h-36 w-full" />
              </div>
            ) : alertsQuery.isError ? (
              <div className="flex h-44 flex-col items-center justify-center gap-2 text-center text-xs text-rose-600">
                <AlertCircle className="h-5 w-5" />
                <p>Failed to load alert metrics</p>
                <Button variant="outline" size="sm" onClick={() => alertsQuery.refetch()} className="text-xs h-7">
                  Retry
                </Button>
              </div>
            ) : (
              <AlertChart
                newCount={newAlertsCount}
                acknowledgedCount={ackAlertsCount}
                investigatingCount={investAlertsCount}
                resolvedCount={resolvedAlertsCount}
              />
            )}
            <div className="mt-3 flex items-start gap-2 rounded-lg border border-border bg-card/40 p-2.5 text-[11px] text-muted-foreground">
              <Info className="h-4 w-4 shrink-0 mt-0.5 text-primary" />
              <span>
                Surveillance alerts indicate statistical upward deviation from baseline threshold ($S_t \ge h$), and do not represent confirmed clinical outbreaks.
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* E. Recent Surveillance Alerts */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <div>
            <CardTitle className="text-base font-semibold">Recent Surveillance Alerts</CardTitle>
            <CardDescription className="text-xs">
              Threshold exceedance events requiring epidemiological review
            </CardDescription>
          </div>
          <Button variant="outline" size="sm" asChild className="text-xs h-7 gap-1">
            <Link href="/alerts">
              View All Alerts
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </CardHeader>
        <CardContent>
          {alertsQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : alertsQuery.isError ? (
            <div className="flex flex-col items-center justify-center p-6 text-center text-xs text-rose-600">
              <AlertCircle className="h-5 w-5 mb-1" />
              <p>Failed to load surveillance alerts</p>
              <Button variant="outline" size="sm" onClick={() => alertsQuery.refetch()} className="mt-2 text-xs">
                Retry
              </Button>
            </div>
          ) : alerts.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-8 text-center border border-dashed border-border/80 rounded-lg">
              <CheckCircle2 className="h-8 w-8 text-emerald-500 mb-2" />
              <p className="text-xs font-semibold text-foreground">Zero Active Alerts</p>
              <p className="text-[11px] text-muted-foreground mt-1 max-w-sm">
                No statistical threshold exceedances recorded for {selectedLab?.name || "this facility"}. All monitored streams are operating within baseline parameters.
              </p>
            </div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-xs">Alert ID</TableHead>
                    <TableHead className="text-xs">Pathogen &times; Antibiotic</TableHead>
                    <TableHead className="text-xs">Month</TableHead>
                    <TableHead className="text-xs text-right">CUSUM Score (S_t)</TableHead>
                    <TableHead className="text-xs text-right">Threshold (h)</TableHead>
                    <TableHead className="text-xs text-right">Observed vs Base</TableHead>
                    <TableHead className="text-xs text-center">Status</TableHead>
                    <TableHead className="text-xs text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {alerts.slice(0, 5).map((alert) => {
                    const orgName = alert.organism?.scientific_name || alert.organism?.species || "Pathogen";
                    const abxName = alert.antibiotic?.name || "Antibiotic";
                    const pObs = (alert.observed_proportion * 100).toFixed(1);
                    const p0 = (alert.baseline_probability * 100).toFixed(1);

                    return (
                      <TableRow key={alert.id}>
                        <TableCell className="font-mono text-[11px] text-muted-foreground">
                          {alert.id.slice(0, 8)}...
                        </TableCell>
                        <TableCell className="text-xs font-medium">
                          <span className="text-foreground">{orgName}</span>
                          <span className="text-muted-foreground"> / {abxName}</span>
                        </TableCell>
                        <TableCell className="text-xs font-mono">{alert.alert_month}</TableCell>
                        <TableCell className="text-xs font-mono text-right font-semibold text-rose-600 dark:text-rose-400">
                          {alert.cusum_score.toFixed(2)}
                        </TableCell>
                        <TableCell className="text-xs font-mono text-right text-muted-foreground">
                          {alert.decision_threshold.toFixed(2)}
                        </TableCell>
                        <TableCell className="text-xs font-mono text-right">
                          <span className="font-semibold text-foreground">{pObs}%</span>
                          <span className="text-muted-foreground text-[10px]"> (base {p0}%)</span>
                        </TableCell>
                        <TableCell className="text-center">
                          <Badge
                            variant={
                              alert.alert_status === AlertStatus.NEW
                                ? "destructive"
                                : alert.alert_status === AlertStatus.RESOLVED
                                ? "success"
                                : "warning"
                            }
                            className="text-[10px] px-1.5 py-0"
                          >
                            {alert.alert_status}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-6 px-2 text-[11px]"
                            onClick={() => {
                              setInspectAlert(alert);
                              setInspectOpen(true);
                            }}
                          >
                            <Eye className="h-3 w-3 mr-1" />
                            Inspect
                          </Button>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* F. Recent Detection Runs */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <div>
            <CardTitle className="text-base font-semibold">Recent CUSUM Detection Runs</CardTitle>
            <CardDescription className="text-xs">
              Sequential surveillance monitoring execution history
            </CardDescription>
          </div>
          <Button variant="outline" size="sm" asChild className="text-xs h-7 gap-1">
            <Link href="/monitoring">
              View Detection History
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </CardHeader>
        <CardContent>
          {runsQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : runsQuery.isError ? (
            <div className="flex flex-col items-center justify-center p-6 text-center text-xs text-rose-600">
              <AlertCircle className="h-5 w-5 mb-1" />
              <p>Failed to load detection run history</p>
              <Button variant="outline" size="sm" onClick={() => runsQuery.refetch()} className="mt-2 text-xs">
                Retry
              </Button>
            </div>
          ) : runs.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-8 text-center border border-dashed border-border/80 rounded-lg">
              <Clock className="h-8 w-8 text-muted-foreground/60 mb-2" />
              <p className="text-xs font-semibold text-foreground">No Surveillance Runs Recorded</p>
              <p className="text-[11px] text-muted-foreground mt-1 max-w-sm">
                No prospective CUSUM runs have been triggered for this facility yet. Qualify baseline assessments to initiate monitoring.
              </p>
            </div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-xs">Execution Date</TableHead>
                    <TableHead className="text-xs">Pathogen &times; Antibiotic</TableHead>
                    <TableHead className="text-xs">Monitored Window</TableHead>
                    <TableHead className="text-xs text-right">Scored Months</TableHead>
                    <TableHead className="text-xs text-right">Alarms Raised</TableHead>
                    <TableHead className="text-xs text-center">Execution Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {runs.slice(0, 5).map((run) => {
                    const orgName = run.organism?.scientific_name || run.organism?.species || "Pathogen";
                    const abxName = run.antibiotic?.name || "Antibiotic";
                    const execDate = new Date(run.executed_at).toLocaleDateString();

                    return (
                      <TableRow key={run.id}>
                        <TableCell className="text-xs font-mono text-muted-foreground">
                          {execDate}
                        </TableCell>
                        <TableCell className="text-xs font-medium">
                          <span className="text-foreground">{orgName}</span>
                          <span className="text-muted-foreground"> / {abxName}</span>
                        </TableCell>
                        <TableCell className="text-xs font-mono">
                          {run.monitoring_start_month} &rarr; {run.monitoring_end_month}
                        </TableCell>
                        <TableCell className="text-xs font-mono text-right">
                          {run.scored_months_count}
                        </TableCell>
                        <TableCell className="text-xs font-mono text-right font-semibold">
                          <span className={run.total_alerts_count > 0 ? "text-rose-600 dark:text-rose-400" : "text-foreground"}>
                            {run.total_alerts_count}
                          </span>
                        </TableCell>
                        <TableCell className="text-center">
                          <Badge
                            variant={run.run_status === "COMPLETED" ? "success" : "destructive"}
                            className="text-[10px] px-1.5 py-0"
                          >
                            {run.run_status}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Alert Detail Inspection Modal */}
      <AlertDetailDialog
        alert={inspectAlert}
        open={inspectOpen}
        onOpenChange={setInspectOpen}
      />
    </div>
  );
}
