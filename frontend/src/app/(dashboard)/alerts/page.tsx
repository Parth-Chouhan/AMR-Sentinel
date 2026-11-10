"use client";

import * as React from "react";
import { Building2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { useLaboratories } from "@/lib/api/queries";
import { AlertList } from "@/components/alerts/alert-list";
import { AlertDetailDialog } from "@/components/alerts/alert-detail-dialog";
import { AlertActionDialog } from "@/components/alerts/alert-action-dialog";
import { SurveillanceAlert } from "@/types/api";
import { useQueryClient } from "@tanstack/react-query";

export default function AlertsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const labsQuery = useLaboratories();
  const laboratories = React.useMemo(() => labsQuery.data || [], [labsQuery.data]);

  const [selectedLabId, setSelectedLabId] = React.useState<string | null>(null);

  // Modals state
  const [inspectAlert, setInspectAlert] = React.useState<SurveillanceAlert | null>(null);
  const [inspectOpen, setInspectOpen] = React.useState(false);

  const [actionAlert, setActionAlert] = React.useState<SurveillanceAlert | null>(null);
  const [actionOpen, setActionOpen] = React.useState(false);

  // Compute active lab ID
  const activeLabId = React.useMemo(() => {
    if (selectedLabId && laboratories.some((l) => l.id === selectedLabId)) {
      return selectedLabId;
    }
    const userAssignedLab = user?.memberships?.[0]?.laboratory_id;
    const matched = laboratories.find((l) => l.id === userAssignedLab);
    return matched ? matched.id : laboratories[0]?.id || null;
  }, [selectedLabId, laboratories, user]);

  const handleInspect = (alert: SurveillanceAlert) => {
    setInspectAlert(alert);
    setInspectOpen(true);
  };

  const handleManage = (alert: SurveillanceAlert) => {
    setActionAlert(alert);
    setActionOpen(true);
  };

  const handleActionSuccess = (updatedAlert: SurveillanceAlert) => {
    queryClient.invalidateQueries({ queryKey: ["alerts"] });
    if (inspectAlert && inspectAlert.id === updatedAlert.id) {
      setInspectAlert(updatedAlert);
    }
  };

  return (
    <div className="space-y-6">
      {/* Module Header & Facility Selector */}
      <div className="flex flex-col gap-4 border-b border-border pb-5 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-foreground md:text-2xl">
              Surveillance Alerts & Lifecycle Workflow
            </h2>
            <Badge variant="outline" className="font-mono text-xs">
              Early-Warning Alarms
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            Manage prospective CUSUM threshold alarms ($S_t \ge h$), document epidemiological investigations, and record auditable clinical resolutions.
          </p>
        </div>

        {/* Facility Selector */}
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-muted-foreground" />
          <select
            id="facility-selector-alerts"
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

      {/* Main Alert List */}
      <AlertList
        laboratoryId={activeLabId}
        onInspect={handleInspect}
        onManage={handleManage}
      />

      {/* Detail Dialog */}
      <AlertDetailDialog
        alert={inspectAlert}
        open={inspectOpen}
        onOpenChange={setInspectOpen}
        onManageAction={handleManage}
      />

      {/* Action Dialog */}
      <AlertActionDialog
        alert={actionAlert}
        open={actionOpen}
        onOpenChange={setActionOpen}
        onSuccess={handleActionSuccess}
      />
    </div>
  );
}
