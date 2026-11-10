"use client";

import * as React from "react";
import {
  Filter,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ShieldAlert,
  Eye,
  ShieldCheck,
  Scale,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { canOverrideBaseline } from "@/lib/auth/rbac";
import { useBaselineAssessments, useOrganisms, useAntibiotics } from "@/lib/api/queries";
import { BaselineAssessment, BaselineEligibilityStatus } from "@/types/api";

interface BaselineHistoryTableProps {
  laboratoryId: string | null;
  onInspect: (assessment: BaselineAssessment) => void;
  onOverride: (assessment: BaselineAssessment) => void;
}

export function BaselineHistoryTable({
  laboratoryId,
  onInspect,
  onOverride,
}: BaselineHistoryTableProps) {
  const { user } = useAuth();
  const canOverride = canOverrideBaseline(user);

  const [organismId, setOrganismId] = React.useState<string>("");
  const [antibioticId, setAntibioticId] = React.useState<string>("");
  const [integrityStatus, setIntegrityStatus] = React.useState<string>("");
  const [page, setPage] = React.useState(0);
  const limit = 50;

  const organismsQuery = useOrganisms();
  const antibioticsQuery = useAntibiotics();

  const baselinesQuery = useBaselineAssessments({
    laboratoryId,
    organismId: organismId || undefined,
    antibioticId: antibioticId || undefined,
    integrityStatus: integrityStatus || undefined,
    limit,
    offset: page * limit,
  });

  const baselines = baselinesQuery.data || [];

  const handleResetFilters = () => {
    setOrganismId("");
    setAntibioticId("");
    setIntegrityStatus("");
    setPage(0);
  };

  const getStatusBadge = (b: BaselineAssessment) => {
    switch (b.integrity_status) {
      case BaselineEligibilityStatus.ACCEPTED:
        return (
          <Badge
            variant="outline"
            className="border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 gap-1 text-[11px]"
          >
            <CheckCircle2 className="h-3 w-3" />
            ACCEPTED
          </Badge>
        );
      case BaselineEligibilityStatus.REVIEW:
        if (b.is_override_approved) {
          return (
            <Badge
              variant="outline"
              className="border-amber-500/30 bg-amber-500/15 text-amber-700 dark:text-amber-400 gap-1 text-[11px]"
            >
              <ShieldCheck className="h-3 w-3" />
              REVIEW (OVERRIDDEN)
            </Badge>
          );
        }
        return (
          <Badge
            variant="outline"
            className="border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400 gap-1 text-[11px]"
          >
            <AlertTriangle className="h-3 w-3" />
            REVIEW PENDING
          </Badge>
        );
      case BaselineEligibilityStatus.REJECTED:
        return (
          <Badge
            variant="outline"
            className="border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400 gap-1 text-[11px]"
          >
            <XCircle className="h-3 w-3" />
            REJECTED
          </Badge>
        );
      default:
        return <Badge variant="secondary">{b.integrity_status}</Badge>;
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
              <CardTitle className="text-sm font-semibold">Filter Baseline Records</CardTitle>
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
            {/* Organism Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-baseline-organism" className="text-xs font-medium text-foreground">
                Pathogen / Organism
              </label>
              <select
                id="filter-baseline-organism"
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
              <label htmlFor="filter-baseline-antibiotic" className="text-xs font-medium text-foreground">
                Antimicrobial Agent
              </label>
              <select
                id="filter-baseline-antibiotic"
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

            {/* Integrity Status Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-baseline-status" className="text-xs font-medium text-foreground">
                Integrity Status
              </label>
              <select
                id="filter-baseline-status"
                value={integrityStatus}
                onChange={(e) => {
                  setIntegrityStatus(e.target.value);
                  setPage(0);
                }}
                className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">All Integrity Statuses</option>
                <option value="ACCEPTED">ACCEPTED (Surveillance Ready)</option>
                <option value="REVIEW">REVIEW (Pending or Overridden)</option>
                <option value="REJECTED">REJECTED (Structural Failure)</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Table Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-sm font-semibold">Baseline Integrity Assessments</CardTitle>
              <CardDescription className="text-xs">
                Historical calibration baselines ($p_0$) evaluated for prospective surveillance eligibility.
              </CardDescription>
            </div>
            <Badge variant="outline" className="font-mono text-xs">
              Count: {baselines.length}
            </Badge>
          </div>
        </CardHeader>
        <CardContent>
          {baselinesQuery.isLoading ? (
            <div className="space-y-2 py-8 text-center text-xs text-muted-foreground">
              <div className="animate-spin inline-block h-5 w-5 border-2 border-primary border-t-transparent rounded-full mb-2" />
              <p>Loading historical baseline assessments...</p>
            </div>
          ) : baselines.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted-foreground">
              <Scale className="mx-auto h-8 w-8 text-muted-foreground/50 mb-2" />
              <p className="font-medium text-foreground">No baseline assessments found</p>
              <p className="mt-1">
                {laboratoryId
                  ? "Run a baseline assessment above or adjust your filter parameters."
                  : "Please select an active laboratory facility to view baseline assessments."}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left font-medium text-muted-foreground">
                    <th className="py-2.5 px-3">Pathogen & Antimicrobial</th>
                    <th className="py-2.5 px-3">Calibration Window</th>
                    <th className="py-2.5 px-3 text-right">Pooled p₀</th>
                    <th className="py-2.5 px-3 text-right">Wilson 95% CI</th>
                    <th className="py-2.5 px-3 text-right">Sample (Tested / Res)</th>
                    <th className="py-2.5 px-3 text-center">Status</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {baselines.map((b) => {
                    const orgName = b.organism?.scientific_name || "Unknown Pathogen";
                    const abxName = b.antibiotic?.name || "Unknown Antibiotic";
                    const p0 = b.baseline_probability !== null ? `${(b.baseline_probability * 100).toFixed(2)}%` : "—";
                    const ciLower = b.ci_lower_95 !== null ? `${(b.ci_lower_95 * 100).toFixed(2)}%` : "—";
                    const ciUpper = b.ci_upper_95 !== null ? `${(b.ci_upper_95 * 100).toFixed(2)}%` : "—";

                    // An override is eligible only if status === REVIEW and user has override role
                    const canActOnOverride = canOverride && b.integrity_status === BaselineEligibilityStatus.REVIEW;

                    return (
                      <tr key={b.id} className="hover:bg-muted/30 transition-colors">
                        <td className="py-2.5 px-3">
                          <div className="font-medium text-foreground">{orgName}</div>
                          <div className="text-[11px] text-muted-foreground">{abxName}</div>
                        </td>
                        <td className="py-2.5 px-3 font-mono text-[11px]">
                          <div>{b.calibration_start_month} → {b.calibration_end_month}</div>
                          <div className="text-muted-foreground">{b.calibration_months_count} months ({b.valid_observations_count} valid)</div>
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono font-medium">
                          {p0}
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono text-[11px] text-muted-foreground">
                          [{ciLower}, {ciUpper}]
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono text-[11px]">
                          <div>{b.total_tested.toLocaleString()} tested</div>
                          <div className="text-muted-foreground">{b.total_resistant.toLocaleString()} resistant</div>
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          {getStatusBadge(b)}
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            <Button
                              variant="outline"
                              size="sm"
                              className="h-7 px-2 text-xs"
                              onClick={() => onInspect(b)}
                              title="Inspect Assessment Details"
                            >
                              <Eye className="h-3.5 w-3.5 mr-1" />
                              Inspect
                            </Button>

                            {canActOnOverride && (
                              <Button
                                variant="outline"
                                size="sm"
                                className="h-7 px-2 text-xs border-amber-500/40 text-amber-700 dark:text-amber-400 hover:bg-amber-500/10"
                                onClick={() => onOverride(b)}
                                title={b.is_override_approved ? "Update Override Justification" : "Authorize Review Override"}
                              >
                                <ShieldAlert className="h-3.5 w-3.5 mr-1" />
                                {b.is_override_approved ? "Override Edit" : "Override"}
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
              Page {page + 1} &bull; Showing up to {limit} baselines per page
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0 || baselinesQuery.isLoading}
                className="h-7 px-2 text-xs"
              >
                <ChevronLeft className="h-3 w-3 mr-1" />
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => p + 1)}
                disabled={baselines.length < limit || baselinesQuery.isLoading}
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

