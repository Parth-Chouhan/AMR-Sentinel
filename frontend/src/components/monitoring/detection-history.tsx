"use client";

import * as React from "react";
import {
  Filter,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  Eye,
  Activity,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useDetectionRuns, useOrganisms, useAntibiotics } from "@/lib/api/queries";
import { DetectionRun } from "@/types/api";

interface DetectionHistoryProps {
  laboratoryId: string | null;
  onInspect: (run: DetectionRun) => void;
}

export function DetectionHistory({
  laboratoryId,
  onInspect,
}: DetectionHistoryProps) {
  const [organismId, setOrganismId] = React.useState<string>("");
  const [antibioticId, setAntibioticId] = React.useState<string>("");
  const [page, setPage] = React.useState(0);
  const limit = 50;

  const organismsQuery = useOrganisms();
  const antibioticsQuery = useAntibiotics();

  const runsQuery = useDetectionRuns({
    laboratoryId,
    organismId: organismId || undefined,
    antibioticId: antibioticId || undefined,
    limit,
    offset: page * limit,
  });

  const runs = runsQuery.data || [];

  const handleResetFilters = () => {
    setOrganismId("");
    setAntibioticId("");
    setPage(0);
  };

  return (
    <div className="space-y-4">
      {/* Filters Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-primary" />
              <CardTitle className="text-sm font-semibold">Filter Detection History</CardTitle>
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
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {/* Organism Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-run-organism" className="text-xs font-medium text-foreground">
                Pathogen / Organism
              </label>
              <select
                id="filter-run-organism"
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
              <label htmlFor="filter-run-antibiotic" className="text-xs font-medium text-foreground">
                Antimicrobial Agent
              </label>
              <select
                id="filter-run-antibiotic"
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

      {/* Runs Table Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-sm font-semibold">Surveillance Detection Run Logs</CardTitle>
              <CardDescription className="text-xs">
                Historical record of Phase II CUSUM prospective change-point detection executions.
              </CardDescription>
            </div>
            <Badge variant="outline" className="font-mono text-xs">
              Count: {runs.length}
            </Badge>
          </div>
        </CardHeader>
        <CardContent>
          {runsQuery.isLoading ? (
            <div className="space-y-2 py-8 text-center text-xs text-muted-foreground">
              <div className="animate-spin inline-block h-5 w-5 border-2 border-primary border-t-transparent rounded-full mb-2" />
              <p>Loading detection run history...</p>
            </div>
          ) : runs.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted-foreground">
              <Activity className="mx-auto h-8 w-8 text-muted-foreground/50 mb-2" />
              <p className="font-medium text-foreground">No surveillance detection runs recorded</p>
              <p className="mt-1">
                {laboratoryId
                  ? "Execute a CUSUM surveillance run above or adjust your filter parameters."
                  : "Please select an active laboratory facility to view surveillance history."}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left font-medium text-muted-foreground">
                    <th className="py-2.5 px-3">Executed At</th>
                    <th className="py-2.5 px-3">Pathogen & Antimicrobial</th>
                    <th className="py-2.5 px-3">Monitored Period</th>
                    <th className="py-2.5 px-3 text-right">Scored Months</th>
                    <th className="py-2.5 px-3 text-right">Total Alerts</th>
                    <th className="py-2.5 px-3 text-center">Status</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {runs.map((r) => {
                    const orgName = r.organism?.scientific_name || "Unknown Pathogen";
                    const abxName = r.antibiotic?.name || "Unknown Antibiotic";

                    return (
                      <tr key={r.id} className="hover:bg-muted/30 transition-colors">
                        <td className="py-2.5 px-3 font-mono text-[11px] text-muted-foreground">
                          {new Date(r.executed_at).toLocaleString()}
                        </td>
                        <td className="py-2.5 px-3">
                          <div className="font-medium text-foreground">{orgName}</div>
                          <div className="text-[11px] text-muted-foreground">{abxName}</div>
                        </td>
                        <td className="py-2.5 px-3 font-mono text-[11px]">
                          {r.monitoring_start_month} → {r.monitoring_end_month}
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono text-[11px]">
                          {r.scored_months_count}
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono text-[11px]">
                          <span
                            className={
                              r.total_alerts_count > 0
                                ? "font-bold text-rose-600 dark:text-rose-400"
                                : "text-emerald-600 dark:text-emerald-400"
                            }
                          >
                            {r.total_alerts_count}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          <Badge
                            variant="outline"
                            className={
                              r.run_status === "COMPLETED"
                                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-[10px]"
                                : "border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400 text-[10px]"
                            }
                          >
                            {r.run_status}
                          </Badge>
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          <Button
                            variant="outline"
                            size="sm"
                            className="h-7 px-2 text-xs"
                            onClick={() => onInspect(r)}
                          >
                            <Eye className="h-3.5 w-3.5 mr-1" />
                            Inspect
                          </Button>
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
              Page {page + 1} &bull; Showing up to {limit} runs per page
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0 || runsQuery.isLoading}
                className="h-7 px-2 text-xs"
              >
                <ChevronLeft className="h-3 w-3 mr-1" />
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => p + 1)}
                disabled={runs.length < limit || runsQuery.isLoading}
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
