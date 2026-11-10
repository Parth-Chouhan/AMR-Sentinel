"use client";

import * as React from "react";
import { History, Search, RefreshCw, AlertCircle, ChevronDown, ChevronUp, FileCode } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiClient, ApiError } from "@/lib/api/client";
import { ASTIngestionJob } from "@/types/api";

interface IngestionHistoryProps {
  jobs: ASTIngestionJob[];
  onJobLoaded?: (job: ASTIngestionJob) => void;
}

export function IngestionHistory({ jobs, onJobLoaded }: IngestionHistoryProps) {
  const [lookupId, setLookupId] = React.useState("");
  const [isSearching, setIsSearching] = React.useState(false);
  const [searchError, setSearchError] = React.useState<string | null>(null);
  const [expandedJobId, setExpandedJobId] = React.useState<string | null>(null);

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lookupId.trim()) return;

    setIsSearching(true);
    setSearchError(null);

    try {
      const job = await apiClient.get<ASTIngestionJob>(`/ast/ingestion-jobs/${lookupId.trim()}`);
      onJobLoaded?.(job);
      setExpandedJobId(job.id);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 404) {
        setSearchError("Ingestion job not found for this identifier.");
      } else if (err instanceof ApiError) {
        setSearchError(`Error ${err.status}: ${String(err.detail)}`);
      } else {
        setSearchError("Failed to lookup ingestion job.");
      }
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Search / Lookup Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-sm font-semibold">Inspect Ingestion Job</CardTitle>
              <CardDescription className="text-xs">
                Retrieve real-time processing status and row-level validation feedback via Job UUID.
              </CardDescription>
            </div>
            <Badge variant="outline" className="font-mono text-[10px]">
              GET /api/v1/ast/ingestion-jobs/:id
            </Badge>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleLookup} className="flex gap-2">
            <Input
              type="text"
              placeholder="Paste Ingestion Job UUID (e.g. 123e4567-e89b-12d3-a456-426614174000)..."
              value={lookupId}
              onChange={(e) => setLookupId(e.target.value)}
              className="font-mono text-xs"
            />
            <Button type="submit" disabled={!lookupId.trim() || isSearching} className="text-xs shrink-0">
              {isSearching ? <RefreshCw className="h-3.5 w-3.5 animate-spin mr-1" /> : <Search className="h-3.5 w-3.5 mr-1" />}
              Lookup Job
            </Button>
          </form>
          {searchError && (
            <p className="mt-2 text-xs text-rose-600 flex items-center gap-1">
              <AlertCircle className="h-3.5 w-3.5" />
              {searchError}
            </p>
          )}
        </CardContent>
      </Card>

      {/* Jobs Log */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-primary" />
              <CardTitle className="text-sm font-semibold">Active Session Ingestion Jobs</CardTitle>
            </div>
            <span className="text-xs text-muted-foreground font-mono">
              {jobs.length} recorded
            </span>
          </div>
          <CardDescription className="text-xs">
            Audit history of AST batches uploaded during this surveillance session.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {jobs.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-8 text-center border border-dashed border-border rounded-lg">
              <FileCode className="h-8 w-8 text-muted-foreground/60 mb-2" />
              <p className="text-xs font-semibold text-foreground">No Ingestion Jobs In Session</p>
              <p className="text-[11px] text-muted-foreground mt-1 max-w-sm">
                Upload a CSV or JSON dataset in the &quot;Ingest Datasets&quot; tab or enter an existing Job ID above to inspect validation records.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {jobs.map((job) => {
                const isExpanded = expandedJobId === job.id;
                const createdDate = new Date(job.created_at).toLocaleString();

                return (
                  <div key={job.id} className="rounded-lg border border-border p-4 space-y-3">
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-bold text-foreground">
                            {job.source_filename}
                          </span>
                          <Badge variant="outline" className="text-[10px] uppercase font-mono">
                            {job.source_format}
                          </Badge>
                          <Badge
                            variant={
                              job.status === "COMPLETED"
                                ? "success"
                                : job.status === "FAILED"
                                ? "destructive"
                                : "warning"
                            }
                            className="text-[10px] px-1.5 py-0"
                          >
                            {job.status}
                          </Badge>
                        </div>
                        <p className="text-[11px] text-muted-foreground font-mono">
                          ID: {job.id} • Submitted: {createdDate}
                        </p>
                      </div>

                      {/* Summary Metrics */}
                      <div className="flex items-center gap-4 text-xs font-mono">
                        <div>
                          <span className="text-muted-foreground text-[10px] block">Total</span>
                          <span className="font-semibold text-foreground">{job.total_rows}</span>
                        </div>
                        <div>
                          <span className="text-emerald-600 dark:text-emerald-400 text-[10px] block">Accepted</span>
                          <span className="font-semibold text-emerald-600 dark:text-emerald-400">{job.accepted_rows}</span>
                        </div>
                        <div>
                          <span className="text-rose-600 dark:text-rose-400 text-[10px] block">Rejected</span>
                          <span className="font-semibold text-rose-600 dark:text-rose-400">{job.rejected_rows}</span>
                        </div>
                      </div>
                    </div>

                    {/* Expand/Collapse Validation Details */}
                    {job.validation_errors && job.validation_errors.length > 0 && (
                      <div className="border-t border-border/50 pt-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setExpandedJobId(isExpanded ? null : job.id)}
                          className="h-7 text-xs text-muted-foreground hover:text-foreground gap-1 p-0"
                        >
                          {isExpanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                          {isExpanded ? "Hide" : "Show"} Row-Level Rejection Feedback ({job.validation_errors.length})
                        </Button>

                        {isExpanded && (
                          <div className="mt-2 max-h-52 overflow-y-auto rounded border border-border text-xs">
                            <table className="w-full text-left">
                              <thead className="bg-muted/50 text-[11px] text-muted-foreground font-semibold sticky top-0">
                                <tr>
                                  <th className="p-2">Row</th>
                                  <th className="p-2">Isolate</th>
                                  <th className="p-2">Field</th>
                                  <th className="p-2">Reason</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-border">
                                {job.validation_errors.map((err, idx) => (
                                  <tr key={idx} className="hover:bg-accent/40 text-[11px]">
                                    <td className="p-2 font-mono font-bold text-foreground">#{err.row_index}</td>
                                    <td className="p-2 font-mono text-muted-foreground">{err.isolate_id || "—"}</td>
                                    <td className="p-2 font-semibold text-rose-600 dark:text-rose-400">{err.field || "Schema"}</td>
                                    <td className="p-2 text-muted-foreground">{err.rejection_reason || "Invalid"}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

