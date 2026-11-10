"use client";

import * as React from "react";
import {
  UploadCloud,
  History,
  Calendar,
  Building2,
  TableProperties,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { useLaboratories } from "@/lib/api/queries";
import { ASTUpload } from "@/components/ast/ast-upload";
import { IngestionHistory } from "@/components/ast/ingestion-history";
import { ObservationExplorer } from "@/components/ast/observation-explorer";
import { MonthlyAggregates } from "@/components/ast/monthly-aggregates";
import { ASTIngestionJob } from "@/types/api";

type AstTab = "explorer" | "upload" | "history" | "aggregates";

export default function AstPage() {
  const { user } = useAuth();
  const labsQuery = useLaboratories();
  const laboratories = React.useMemo(() => labsQuery.data || [], [labsQuery.data]);

  const [activeTab, setActiveTab] = React.useState<AstTab>("explorer");
  const [selectedLabId, setSelectedLabId] = React.useState<string | null>(null);

  // Ingestion jobs tracked in current session
  const [sessionJobs, setSessionJobs] = React.useState<ASTIngestionJob[]>([]);

  // Compute active lab ID
  const activeLabId = React.useMemo(() => {
    if (selectedLabId && laboratories.some((l) => l.id === selectedLabId)) {
      return selectedLabId;
    }
    const userAssignedLab = user?.memberships?.[0]?.laboratory_id;
    const matched = laboratories.find((l) => l.id === userAssignedLab);
    return matched ? matched.id : laboratories[0]?.id || null;
  }, [selectedLabId, laboratories, user]);

  const handleJobCreated = (job: ASTIngestionJob) => {
    setSessionJobs((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
  };

  const handleJobLoaded = (job: ASTIngestionJob) => {
    setSessionJobs((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
  };

  return (
    <div className="space-y-6">
      {/* Module Header & Facility Selector */}
      <div className="flex flex-col gap-4 border-b border-border pb-5 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-foreground md:text-2xl">
              AST Observations & Data Ingestion
            </h2>
            <Badge variant="outline" className="font-mono text-xs">
              /api/v1/ast/*
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            Ingest raw CSV/JSON isolate records, inspect granular testing measurements, and compute monthly surveillance series.
          </p>
        </div>

        {/* Facility Selector */}
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-primary shrink-0" />
          <label htmlFor="ast-facility-select" className="text-xs font-medium text-muted-foreground">
            Active Facility:
          </label>
          <select
            id="ast-facility-select"
            value={activeLabId || ""}
            onChange={(e) => setSelectedLabId(e.target.value)}
            className="h-8 rounded-md border border-input bg-background px-2.5 py-1 text-xs font-medium text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
          >
            {laboratories.length === 0 ? (
              <option value="">No facilities registered</option>
            ) : (
              laboratories.map((lab) => (
                <option key={lab.id} value={lab.id}>
                  {lab.lab_code} — {lab.name}
                </option>
              ))
            )}
          </select>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-border">
        <button
          type="button"
          onClick={() => setActiveTab("explorer")}
          className={`flex items-center gap-2 border-b-2 px-4 py-2 text-xs font-semibold transition-colors ${
            activeTab === "explorer"
              ? "border-primary text-primary"
              : "border-transparent text-muted-foreground hover:border-border hover:text-foreground"
          }`}
        >
          <TableProperties className="h-4 w-4" />
          Observation Explorer
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("upload")}
          className={`flex items-center gap-2 border-b-2 px-4 py-2 text-xs font-semibold transition-colors ${
            activeTab === "upload"
              ? "border-primary text-primary"
              : "border-transparent text-muted-foreground hover:border-border hover:text-foreground"
          }`}
        >
          <UploadCloud className="h-4 w-4" />
          Ingest Datasets (Upload)
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("history")}
          className={`flex items-center gap-2 border-b-2 px-4 py-2 text-xs font-semibold transition-colors ${
            activeTab === "history"
              ? "border-primary text-primary"
              : "border-transparent text-muted-foreground hover:border-border hover:text-foreground"
          }`}
        >
          <History className="h-4 w-4" />
          Ingestion Job History
          {sessionJobs.length > 0 && (
            <Badge variant="secondary" className="text-[10px] px-1 py-0 h-4">
              {sessionJobs.length}
            </Badge>
          )}
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("aggregates")}
          className={`flex items-center gap-2 border-b-2 px-4 py-2 text-xs font-semibold transition-colors ${
            activeTab === "aggregates"
              ? "border-primary text-primary"
              : "border-transparent text-muted-foreground hover:border-border hover:text-foreground"
          }`}
        >
          <Calendar className="h-4 w-4" />
          Monthly Aggregations
        </button>
      </div>

      {/* Tab Panels */}
      <div>
        {activeTab === "explorer" && (
          <ObservationExplorer laboratoryId={activeLabId} />
        )}

        {activeTab === "upload" && (
          <ASTUpload
            laboratories={laboratories}
            selectedLabId={activeLabId}
            onJobCreated={handleJobCreated}
          />
        )}

        {activeTab === "history" && (
          <IngestionHistory
            jobs={sessionJobs}
            onJobLoaded={handleJobLoaded}
          />
        )}

        {activeTab === "aggregates" && (
          <MonthlyAggregates laboratoryId={activeLabId} />
        )}
      </div>
    </div>
  );
}
