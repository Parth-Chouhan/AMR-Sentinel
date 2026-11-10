"use client";

import * as React from "react";
import {
  Calendar,
  Play,
  AlertCircle,
  RefreshCw,
  Info,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useMonthlyAggregates,
  useOrganisms,
  useAntibiotics,
} from "@/lib/api/queries";
import { apiClient, ApiError } from "@/lib/api/client";
import { MonthlyASTAggregate, MonthlyAggregationRequest } from "@/types/api";

interface MonthlyAggregatesProps {
  laboratoryId: string | null;
}

export function MonthlyAggregates({ laboratoryId }: MonthlyAggregatesProps) {
  // Query Filters
  const [filterOrgId, setFilterOrgId] = React.useState<string>("");
  const [filterAbxId, setFilterAbxId] = React.useState<string>("");
  const [filterMonth, setFilterMonth] = React.useState<string>("");

  // Computation Form State
  const [showComputeForm, setShowComputeForm] = React.useState(false);
  const [computeOrgId, setComputeOrgId] = React.useState<string>("");
  const [computeAbxId, setComputeAbxId] = React.useState<string>("");
  const [startMonth, setStartMonth] = React.useState<string>("");
  const [endMonth, setEndMonth] = React.useState<string>("");
  const [isComputing, setIsComputing] = React.useState(false);
  const [computeFeedback, setComputeFeedback] = React.useState<string | null>(null);
  const [computeError, setComputeError] = React.useState<string | null>(null);

  // Queries
  const organismsQuery = useOrganisms();
  const antibioticsQuery = useAntibiotics();

  const aggregatesQuery = useMonthlyAggregates({
    laboratoryId,
    organismId: filterOrgId || undefined,
    antibioticId: filterAbxId || undefined,
    yearMonth: filterMonth || undefined,
  });

  const aggregates = aggregatesQuery.data || [];

  const handleCompute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!laboratoryId) {
      setComputeError("Active laboratory context required.");
      return;
    }

    setIsComputing(true);
    setComputeFeedback(null);
    setComputeError(null);

    try {
      const payload: MonthlyAggregationRequest = {
        laboratory_id: laboratoryId,
        organism_id: computeOrgId || undefined,
        antibiotic_id: computeAbxId || undefined,
        start_year_month: startMonth || undefined,
        end_year_month: endMonth || undefined,
      };

      const result = await apiClient.post<MonthlyASTAggregate[]>(
        "/ast/aggregates/compute",
        payload
      );

      setComputeFeedback(`Successfully computed ${result.length} monthly aggregate records.`);
      await aggregatesQuery.refetch();
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setComputeError(typeof err.detail === "string" ? err.detail : `Aggregation failed (${err.status})`);
      } else if (err instanceof Error) {
        setComputeError(err.message || "Network error during aggregation compute.");
      } else {
        setComputeError("An unexpected error occurred.");
      }
    } finally {
      setIsComputing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Trigger Compute Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-sm font-semibold">
                Surveillance Aggregation Engine
              </CardTitle>
              <CardDescription className="text-xs">
                Roll up granular AST records into monthly resistance series enforcing epidemiological denominators.
              </CardDescription>
            </div>
            <Button
              variant={showComputeForm ? "secondary" : "default"}
              size="sm"
              onClick={() => setShowComputeForm(!showComputeForm)}
              className="text-xs gap-1.5"
            >
              <Play className="h-3.5 w-3.5" />
              {showComputeForm ? "Hide Compute Form" : "Trigger Aggregation"}
            </Button>
          </div>
        </CardHeader>

        {showComputeForm && (
          <CardContent className="border-t border-border/60 pt-4">
            <form onSubmit={handleCompute} className="space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
                <div className="space-y-1">
                  <label htmlFor="compute-organism" className="text-xs font-medium text-foreground">
                    Target Pathogen
                  </label>
                  <select
                    id="compute-organism"
                    value={computeOrgId}
                    onChange={(e) => setComputeOrgId(e.target.value)}
                    className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs"
                  >
                    <option value="">All Pathogens</option>
                    {organismsQuery.data?.map((org) => (
                      <option key={org.id} value={org.id}>
                        {org.scientific_name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1">
                  <label htmlFor="compute-antibiotic" className="text-xs font-medium text-foreground">
                    Target Antibiotic
                  </label>
                  <select
                    id="compute-antibiotic"
                    value={computeAbxId}
                    onChange={(e) => setComputeAbxId(e.target.value)}
                    className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs"
                  >
                    <option value="">All Antibiotics</option>
                    {antibioticsQuery.data?.map((abx) => (
                      <option key={abx.id} value={abx.id}>
                        {abx.name} ({abx.code})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1">
                  <label htmlFor="start-month" className="text-xs font-medium text-foreground">
                    Start Month (YYYY-MM)
                  </label>
                  <Input
                    id="start-month"
                    type="text"
                    placeholder="2024-01"
                    pattern="^\d{4}-\d{2}$"
                    value={startMonth}
                    onChange={(e) => setStartMonth(e.target.value)}
                    className="h-8 font-mono text-xs"
                  />
                </div>

                <div className="space-y-1">
                  <label htmlFor="end-month" className="text-xs font-medium text-foreground">
                    End Month (YYYY-MM)
                  </label>
                  <Input
                    id="end-month"
                    type="text"
                    placeholder="2024-12"
                    pattern="^\d{4}-\d{2}$"
                    value={endMonth}
                    onChange={(e) => setEndMonth(e.target.value)}
                    className="h-8 font-mono text-xs"
                  />
                </div>
              </div>

              {computeFeedback && (
                <div className="flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2.5 text-xs text-emerald-700 dark:text-emerald-400">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>{computeFeedback}</span>
                </div>
              )}

              {computeError && (
                <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 p-2.5 text-xs text-destructive">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{computeError}</span>
                </div>
              )}

              <div className="flex justify-end gap-2">
                <Button
                  type="submit"
                  size="sm"
                  disabled={isComputing || !laboratoryId}
                  className="text-xs gap-1.5"
                >
                  {isComputing ? (
                    <>
                      <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                      Computing Aggregations...
                    </>
                  ) : (
                    "Run Aggregation Compute"
                  )}
                </Button>
              </div>
            </form>
          </CardContent>
        )}
      </Card>

      {/* Aggregate Series Table Card */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <div>
            <CardTitle className="text-base font-semibold">Monthly Resistance Series</CardTitle>
            <CardDescription className="text-xs">
              Pre-computed monthly aggregate proportions consumed by CUSUM and baseline evaluation.
            </CardDescription>
          </div>
          <Badge variant="outline" className="font-mono text-xs">
            GET /api/v1/ast/aggregates
          </Badge>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Scientific Disclaimer Banner */}
          <div className="flex items-start gap-2.5 rounded-lg border border-border bg-card/40 p-3 text-xs text-muted-foreground">
            <Info className="h-4 w-4 text-primary shrink-0 mt-0.5" />
            <p>
              Monthly resistance proportions ($r_t / n_t$) reflect laboratory-specific surveillance metrics for statistical change-point detection. They do not constitute national or regional prevalence figures.
            </p>
          </div>

          {/* Filter Controls */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 pb-1">
            <select
              value={filterOrgId}
              onChange={(e) => setFilterOrgId(e.target.value)}
              className="h-8 rounded-md border border-input bg-background px-2 text-xs"
            >
              <option value="">Filter by Pathogen...</option>
              {organismsQuery.data?.map((org) => (
                <option key={org.id} value={org.id}>{org.scientific_name}</option>
              ))}
            </select>
            <select
              value={filterAbxId}
              onChange={(e) => setFilterAbxId(e.target.value)}
              className="h-8 rounded-md border border-input bg-background px-2 text-xs"
            >
              <option value="">Filter by Antibiotic...</option>
              {antibioticsQuery.data?.map((abx) => (
                <option key={abx.id} value={abx.id}>{abx.name}</option>
              ))}
            </select>
            <Input
              type="text"
              placeholder="Filter Month (YYYY-MM)..."
              value={filterMonth}
              onChange={(e) => setFilterMonth(e.target.value)}
              className="h-8 font-mono text-xs"
            />
          </div>

          {/* Table */}
          {aggregatesQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : aggregatesQuery.isError ? (
            <div className="flex flex-col items-center justify-center p-8 text-center text-xs text-rose-600">
              <AlertCircle className="h-6 w-6 mb-2" />
              <p className="font-semibold">Failed to retrieve monthly aggregates</p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => aggregatesQuery.refetch()}
                className="mt-3 text-xs gap-1"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </Button>
            </div>
          ) : aggregates.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-12 text-center border border-dashed border-border rounded-lg">
              <Calendar className="h-8 w-8 text-muted-foreground/60 mb-2" />
              <p className="text-xs font-semibold text-foreground">No Monthly Aggregates Found</p>
              <p className="text-[11px] text-muted-foreground mt-1 max-w-sm">
                No monthly rollups recorded for this facility. Trigger the aggregation engine above to compute monthly series from ingested observations.
              </p>
            </div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-xs">Month (YYYY-MM)</TableHead>
                    <TableHead className="text-xs text-center">Index (t)</TableHead>
                    <TableHead className="text-xs text-right">Tested (n_t)</TableHead>
                    <TableHead className="text-xs text-right">Resistant (r_t)</TableHead>
                    <TableHead className="text-xs text-right">Intermediate</TableHead>
                    <TableHead className="text-xs text-right">Susceptible</TableHead>
                    <TableHead className="text-xs text-right">Resistance Rate</TableHead>
                    <TableHead className="text-xs text-center">Data Quality Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {aggregates.map((agg) => {
                    const pct = (agg.raw_resistance_proportion * 100).toFixed(1);

                    return (
                      <TableRow key={agg.id}>
                        <TableCell className="font-mono text-xs font-bold text-foreground">
                          {agg.year_month}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-center text-muted-foreground">
                          t = {agg.month_index}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-right font-semibold">
                          {agg.n_tested}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-right text-rose-600 dark:text-rose-400 font-semibold">
                          {agg.n_resistant}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-right text-muted-foreground">
                          {agg.n_intermediate}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-right text-muted-foreground">
                          {agg.n_susceptible}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-right font-bold text-foreground">
                          {pct}%
                        </TableCell>
                        <TableCell className="text-center">
                          {agg.is_missing_month ? (
                            <Badge variant="destructive" className="text-[10px] px-1.5 py-0 gap-1">
                              <AlertCircle className="h-3 w-3" />
                              Missing (n=0)
                            </Badge>
                          ) : agg.is_sparse_month ? (
                            <Badge variant="warning" className="text-[10px] px-1.5 py-0 gap-1">
                              <AlertTriangle className="h-3 w-3" />
                              Sparse (n &lt; 10)
                            </Badge>
                          ) : (
                            <Badge variant="success" className="text-[10px] px-1.5 py-0">
                              Sufficient (n &ge; 10)
                            </Badge>
                          )}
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
    </div>
  );
}

