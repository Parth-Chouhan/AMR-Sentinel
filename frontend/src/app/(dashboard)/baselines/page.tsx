"use client";

import * as React from "react";
import { History, PlusCircle, Building2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { useLaboratories } from "@/lib/api/queries";
import { BaselineAssessForm } from "@/components/baselines/baseline-assess-form";
import { BaselineHistoryTable } from "@/components/baselines/baseline-history-table";
import { BaselineDetailDialog } from "@/components/baselines/baseline-detail-dialog";
import { BaselineOverrideDialog } from "@/components/baselines/baseline-override-dialog";
import { BaselineAssessment } from "@/types/api";
import { useQueryClient } from "@tanstack/react-query";

type BaselineTab = "history" | "assess";

export default function BaselinesPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const labsQuery = useLaboratories();
  const laboratories = React.useMemo(() => labsQuery.data || [], [labsQuery.data]);

  const [activeTab, setActiveTab] = React.useState<BaselineTab>("history");
  const [selectedLabId, setSelectedLabId] = React.useState<string | null>(null);

  // Modals state
  const [inspectAssessment, setInspectAssessment] = React.useState<BaselineAssessment | null>(null);
  const [inspectOpen, setInspectOpen] = React.useState(false);

  const [overrideAssessment, setOverrideAssessment] = React.useState<BaselineAssessment | null>(null);
  const [overrideOpen, setOverrideOpen] = React.useState(false);

  // Compute active lab ID
  const activeLabId = React.useMemo(() => {
    if (selectedLabId && laboratories.some((l) => l.id === selectedLabId)) {
      return selectedLabId;
    }
    const userAssignedLab = user?.memberships?.[0]?.laboratory_id;
    const matched = laboratories.find((l) => l.id === userAssignedLab);
    return matched ? matched.id : laboratories[0]?.id || null;
  }, [selectedLabId, laboratories, user]);

  const handleInspect = (assessment: BaselineAssessment) => {
    setInspectAssessment(assessment);
    setInspectOpen(true);
  };

  const handleOverride = (assessment: BaselineAssessment) => {
    setOverrideAssessment(assessment);
    setOverrideOpen(true);
  };

  const handleAssessmentCreated = (newAssessment: BaselineAssessment) => {
    // Invalidate baselines query to update history
    queryClient.invalidateQueries({ queryKey: ["baselines"] });
    setInspectAssessment(newAssessment);
    setInspectOpen(true);
  };

  const handleOverrideSuccess = (updatedAssessment: BaselineAssessment) => {
    queryClient.invalidateQueries({ queryKey: ["baselines"] });
    setInspectAssessment(updatedAssessment);
  };

  return (
    <div className="space-y-6">
      {/* Module Header & Facility Selector */}
      <div className="flex flex-col gap-4 border-b border-border pb-5 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-foreground md:text-2xl">
              Statistical Baselines & Integrity Assessment
            </h2>
            <Badge variant="outline" className="font-mono text-xs">
              Phase I Calibration
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            Phase I baseline calibration ($p_0$), Wilson 95% CI, changepoint/trend integrity verification, and authorized expert review overrides.
          </p>
        </div>

        {/* Facility Selector */}
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-muted-foreground" />
          <select
            id="facility-selector-baselines"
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
          Baseline History & Overrides
        </button>

        <button
          onClick={() => setActiveTab("assess")}
          className={`flex items-center gap-1.5 border-b-2 px-4 py-2 font-medium transition-colors ${
            activeTab === "assess"
              ? "border-primary text-foreground"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <PlusCircle className="h-3.5 w-3.5" />
          Assess New Baseline
        </button>
      </div>

      {/* Tab Contents */}
      {activeTab === "history" && (
        <BaselineHistoryTable
          laboratoryId={activeLabId}
          onInspect={handleInspect}
          onOverride={handleOverride}
        />
      )}

      {activeTab === "assess" && (
        <div className="max-w-3xl">
          <BaselineAssessForm
            laboratories={laboratories}
            selectedLabId={activeLabId}
            onAssessmentCreated={handleAssessmentCreated}
          />
        </div>
      )}

      {/* Modal Dialogs */}
      <BaselineDetailDialog
        assessment={inspectAssessment}
        open={inspectOpen}
        onOpenChange={setInspectOpen}
      />

      <BaselineOverrideDialog
        assessment={overrideAssessment}
        open={overrideOpen}
        onOpenChange={setOverrideOpen}
        onSuccess={handleOverrideSuccess}
      />
    </div>
  );
}
