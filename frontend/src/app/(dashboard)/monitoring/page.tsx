"use client";

import * as React from "react";
import { History, Play, Building2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { useLaboratories } from "@/lib/api/queries";
import { DetectionForm } from "@/components/monitoring/detection-form";
import { DetectionHistory } from "@/components/monitoring/detection-history";
import { DetectionDetailDialog } from "@/components/monitoring/detection-detail-dialog";
import { DetectionRun } from "@/types/api";
import { useQueryClient } from "@tanstack/react-query";

type MonitoringTab = "history" | "execute";

export default function MonitoringPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const labsQuery = useLaboratories();
  const laboratories = React.useMemo(() => labsQuery.data || [], [labsQuery.data]);

  const [activeTab, setActiveTab] = React.useState<MonitoringTab>("history");
  const [selectedLabId, setSelectedLabId] = React.useState<string | null>(null);

  // Detail Modal State
  const [inspectRun, setInspectRun] = React.useState<DetectionRun | null>(null);
  const [inspectOpen, setInspectOpen] = React.useState(false);

  // Compute active lab ID
  const activeLabId = React.useMemo(() => {
    if (selectedLabId && laboratories.some((l) => l.id === selectedLabId)) {
      return selectedLabId;
    }
    const userAssignedLab = user?.memberships?.[0]?.laboratory_id;
    const matched = laboratories.find((l) => l.id === userAssignedLab);
    return matched ? matched.id : laboratories[0]?.id || null;
  }, [selectedLabId, laboratories, user]);

  const handleInspect = (run: DetectionRun) => {
    setInspectRun(run);
    setInspectOpen(true);
  };

  const handleRunCreated = (newRun: DetectionRun) => {
    // Invalidate runs query to refresh history
    queryClient.invalidateQueries({ queryKey: ["detection-runs"] });
    setInspectRun(newRun);
    setInspectOpen(true);
  };

  return (
    <div className="space-y-6">
      {/* Module Header & Facility Selector */}
      <div className="flex flex-col gap-4 border-b border-border pb-5 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-foreground md:text-2xl">
              CUSUM Surveillance Monitoring
            </h2>
            <Badge variant="outline" className="font-mono text-xs">
              Phase II Detection
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            Execute prospective binomial log-likelihood ratio CUSUM surveillance (δ=0.10, h=8.0) against qualified Phase I baselines.
          </p>
        </div>

        {/* Facility Selector */}
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-muted-foreground" />
          <select
            id="facility-selector-monitoring"
            value={activeLabId || ""}
            onChange={(e) => setSelectedLabId(e.target.value)}
            className="h-8 rounded-md border border-input bg-background px-3 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
          >
            {laboratories.map((lab) => (
              <option key={lab.id} value={lab.id}>
                {lab.name} ({lab.lab_code})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-border text-xs">
        <button
          onClick={() => setActiveTab("history")}
          className={`flex items-center gap-1.5 border-b-2 px-4 py-2 font-medium transition-colors ${
            activeTab === "history"
              ? "border-primary text-foreground"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <History className="h-3.5 w-3.5" />
          Surveillance Run History
        </button>

        <button
          onClick={() => setActiveTab("execute")}
          className={`flex items-center gap-1.5 border-b-2 px-4 py-2 font-medium transition-colors ${
            activeTab === "execute"
              ? "border-primary text-foreground"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <Play className="h-3.5 w-3.5" />
          Execute CUSUM Surveillance Run
        </button>
      </div>

      {/* Tab Contents */}
      {activeTab === "history" && (
        <DetectionHistory
          laboratoryId={activeLabId}
          onInspect={handleInspect}
        />
      )}

      {activeTab === "execute" && (
        <div className="max-w-3xl">
          <DetectionForm
            laboratories={laboratories}
            selectedLabId={activeLabId}
            onRunCreated={handleRunCreated}
          />
        </div>
      )}

      {/* Detail Dialog */}
      <DetectionDetailDialog
        run={inspectRun}
        open={inspectOpen}
        onOpenChange={setInspectOpen}
      />
    </div>
  );
}
