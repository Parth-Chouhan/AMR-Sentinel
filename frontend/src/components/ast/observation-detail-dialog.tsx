"use client";

import * as React from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { ASTObservation, RawPhenotype } from "@/types/api";
import { Microscope, AlertTriangle } from "lucide-react";

interface ObservationDetailDialogProps {
  observation: ASTObservation | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ObservationDetailDialog({
  observation,
  open,
  onOpenChange,
}: ObservationDetailDialogProps) {
  if (!observation) return null;

  const orgName = observation.organism?.scientific_name || "Unknown Organism";
  const abxName = observation.antibiotic?.name || "Unknown Antibiotic";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Microscope className="h-5 w-5 text-primary" />
            <DialogTitle className="text-base font-semibold">
              AST Observation Provenance
            </DialogTitle>
          </div>
          <DialogDescription className="text-xs text-muted-foreground">
            Granular isolate measurement, testing parameters, and provenance records.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 pt-2 text-xs">
          {/* Duplicate Warning */}
          {observation.is_epidemiological_duplicate && (
            <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-amber-800 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Epidemiological Duplicate Flagged</p>
                <p className="text-[11px] mt-0.5">
                  This record shares isolate, patient, or repeat episode identifiers within the deduplication window. Excluded from valid monthly surveillance denominators.
                </p>
              </div>
            </div>
          )}

          {/* Core Identification */}
          <div className="grid grid-cols-2 gap-3 rounded-lg border border-border bg-card/40 p-3">
            <div>
              <span className="text-[11px] text-muted-foreground">Observation ID:</span>
              <p className="font-mono text-xs font-semibold text-foreground truncate">{observation.id}</p>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground">Isolate Identifier:</span>
              <p className="font-mono text-xs font-semibold text-foreground">{observation.isolate_identifier || "—"}</p>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground">Pathogen:</span>
              <p className="font-semibold text-foreground">{orgName}</p>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground">Antimicrobial Agent:</span>
              <p className="font-semibold text-foreground">{abxName}</p>
            </div>
          </div>

          {/* Quantitative Measurements */}
          <div className="grid grid-cols-3 gap-3 rounded-lg border border-border p-3">
            <div>
              <span className="text-[11px] text-muted-foreground">Minimum Inhibitory Conc.</span>
              <p className="text-sm font-mono font-bold text-foreground">
                {observation.mic_value_mg_l !== null ? (
                  `${observation.measurement_sign || ""}${observation.mic_value_mg_l} mg/L`
                ) : (
                  <span className="text-muted-foreground font-normal">Not tested (MIC)</span>
                )}
              </p>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground">Disk Zone Diameter</span>
              <p className="text-sm font-mono font-bold text-foreground">
                {observation.disk_zone_diameter_mm !== null ? (
                  `${observation.disk_zone_diameter_mm} mm`
                ) : (
                  <span className="text-muted-foreground font-normal">Not tested (Disk)</span>
                )}
              </p>
            </div>
            <div>
              <span className="text-[11px] text-muted-foreground">Raw Phenotype</span>
              <div className="mt-0.5">
                <Badge
                  variant={
                    observation.raw_phenotype === RawPhenotype.RESISTANT
                      ? "destructive"
                      : observation.raw_phenotype === RawPhenotype.SUSCEPTIBLE
                      ? "success"
                      : "warning"
                  }
                  className="font-mono text-[10px]"
                >
                  {observation.raw_phenotype}
                </Badge>
              </div>
            </div>
          </div>

          {/* Testing Methodology & Standard */}
          <div className="grid grid-cols-2 gap-3 text-xs border-t border-border/60 pt-3">
            <div>
              <span className="text-muted-foreground">Collection Date:</span>
              <p className="font-mono font-medium">
                {observation.collection_date}{" "}
                <Badge variant="outline" className="text-[9px] px-1 py-0 ml-1">
                  Precision: {observation.collection_date_precision}
                </Badge>
              </p>
            </div>
            <div>
              <span className="text-muted-foreground">AST Test Date:</span>
              <p className="font-mono font-medium">{observation.ast_test_date || "—"}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Standard Version:</span>
              <p className="font-medium">{observation.standard_version || "—"}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Diagnostic Vendor:</span>
              <p className="font-medium">{observation.vendor || "—"}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Specimen Type:</span>
              <p className="font-medium">{observation.specimen_type || "—"}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Source Dataset:</span>
              <p className="font-mono text-[11px]">{observation.source_dataset}</p>
            </div>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

