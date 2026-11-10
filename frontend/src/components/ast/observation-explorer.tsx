"use client";

import * as React from "react";
import {
  Filter,
  Microscope,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  Eye,
  AlertTriangle,
  RefreshCw,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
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
  useASTObservations,
  useOrganisms,
  useAntibiotics,
} from "@/lib/api/queries";
import { ASTObservation, RawPhenotype } from "@/types/api";
import { ObservationDetailDialog } from "./observation-detail-dialog";

interface ObservationExplorerProps {
  laboratoryId: string | null;
}

export function ObservationExplorer({ laboratoryId }: ObservationExplorerProps) {
  const [organismId, setOrganismId] = React.useState<string>("");
  const [antibioticId, setAntibioticId] = React.useState<string>("");
  const [rawPhenotype, setRawPhenotype] = React.useState<string>("");
  const [page, setPage] = React.useState(0);
  const limit = 50;

  // Selected observation for provenance inspection dialog
  const [selectedObs, setSelectedObs] = React.useState<ASTObservation | null>(null);

  // References queries
  const organismsQuery = useOrganisms();
  const antibioticsQuery = useAntibiotics();

  // Observations query
  const obsQuery = useASTObservations({
    laboratoryId,
    organismId: organismId || undefined,
    antibioticId: antibioticId || undefined,
    rawPhenotype: rawPhenotype || undefined,
    limit,
    offset: page * limit,
  });

  const observations = obsQuery.data || [];

  const handleResetFilters = () => {
    setOrganismId("");
    setAntibioticId("");
    setRawPhenotype("");
    setPage(0);
  };

  return (
    <div className="space-y-6">
      {/* Filters Card */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-primary" />
              <CardTitle className="text-sm font-semibold">Filter Observations</CardTitle>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleResetFilters}
              className="text-xs h-7 text-muted-foreground hover:text-foreground"
            >
              Reset Filters
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {/* Organism Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-organism" className="text-xs font-medium text-foreground">
                Pathogen / Organism
              </label>
              <select
                id="filter-organism"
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
              <label htmlFor="filter-antibiotic" className="text-xs font-medium text-foreground">
                Antimicrobial Agent
              </label>
              <select
                id="filter-antibiotic"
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

            {/* Raw Phenotype Filter */}
            <div className="space-y-1">
              <label htmlFor="filter-phenotype" className="text-xs font-medium text-foreground">
                Reported Phenotype
              </label>
              <select
                id="filter-phenotype"
                value={rawPhenotype}
                onChange={(e) => {
                  setRawPhenotype(e.target.value);
                  setPage(0);
                }}
                className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="">All Phenotypes</option>
                <option value={RawPhenotype.RESISTANT}>Resistant (R)</option>
                <option value={RawPhenotype.INTERMEDIATE}>Intermediate (I)</option>
                <option value={RawPhenotype.SUSCEPTIBLE}>Susceptible (S)</option>
                <option value={RawPhenotype.NOT_DEFINED}>Not Defined / Uninterpretable</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Observations Table Card */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <div>
            <CardTitle className="text-base font-semibold">AST Transactional Observations</CardTitle>
            <CardDescription className="text-xs">
              Isolate-level susceptibility test data with preserved raw quantitative measurements.
            </CardDescription>
          </div>
          <Badge variant="outline" className="font-mono text-xs">
            GET /api/v1/ast/observations
          </Badge>
        </CardHeader>
        <CardContent>
          {obsQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : obsQuery.isError ? (
            <div className="flex flex-col items-center justify-center p-8 text-center text-xs text-rose-600">
              <AlertCircle className="h-6 w-6 mb-2" />
              <p className="font-semibold">Failed to retrieve AST observations</p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => obsQuery.refetch()}
                className="mt-3 text-xs gap-1"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </Button>
            </div>
          ) : observations.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-12 text-center border border-dashed border-border rounded-lg">
              <Microscope className="h-8 w-8 text-muted-foreground/60 mb-2" />
              <p className="text-xs font-semibold text-foreground">No AST Observations Found</p>
              <p className="text-[11px] text-muted-foreground mt-1 max-w-sm">
                No observations match the current filter criteria for this laboratory facility.
              </p>
            </div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-xs">Isolate ID</TableHead>
                    <TableHead className="text-xs">Pathogen</TableHead>
                    <TableHead className="text-xs">Antibiotic</TableHead>
                    <TableHead className="text-xs">Collection Date</TableHead>
                    <TableHead className="text-xs text-right">MIC (mg/L)</TableHead>
                    <TableHead className="text-xs text-right">Disk Zone (mm)</TableHead>
                    <TableHead className="text-xs text-center">Phenotype</TableHead>
                    <TableHead className="text-xs text-center">Duplicate</TableHead>
                    <TableHead className="text-xs text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {observations.map((obs) => {
                    const orgName = obs.organism?.scientific_name || "Organism";
                    const abxName = obs.antibiotic?.name || "Antibiotic";

                    return (
                      <TableRow key={obs.id}>
                        <TableCell className="font-mono text-xs font-medium text-foreground">
                          {obs.isolate_identifier || "—"}
                        </TableCell>
                        <TableCell className="text-xs font-medium text-foreground">
                          {orgName}
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {abxName}
                        </TableCell>
                        <TableCell className="text-xs font-mono">
                          {obs.collection_date}{" "}
                          <span className="text-[10px] text-muted-foreground">
                            ({obs.collection_date_precision})
                          </span>
                        </TableCell>
                        <TableCell className="text-xs font-mono text-right font-medium">
                          {obs.mic_value_mg_l !== null ? (
                            `${obs.measurement_sign || ""}${obs.mic_value_mg_l}`
                          ) : (
                            <span className="text-muted-foreground">—</span>
                          )}
                        </TableCell>
                        <TableCell className="text-xs font-mono text-right font-medium">
                          {obs.disk_zone_diameter_mm !== null ? (
                            `${obs.disk_zone_diameter_mm}`
                          ) : (
                            <span className="text-muted-foreground">—</span>
                          )}
                        </TableCell>
                        <TableCell className="text-center">
                          <Badge
                            variant={
                              obs.raw_phenotype === RawPhenotype.RESISTANT
                                ? "destructive"
                                : obs.raw_phenotype === RawPhenotype.SUSCEPTIBLE
                                ? "success"
                                : "warning"
                            }
                            className="font-mono text-[10px] px-1.5 py-0"
                          >
                            {obs.raw_phenotype}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-center">
                          {obs.is_epidemiological_duplicate ? (
                            <Badge variant="warning" className="text-[9px] px-1 py-0 gap-0.5">
                              <AlertTriangle className="h-2.5 w-2.5" />
                              Duplicate
                            </Badge>
                          ) : (
                            <span className="text-[10px] text-muted-foreground font-mono">No</span>
                          )}
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => setSelectedObs(obs)}
                            className="h-7 px-2 text-xs text-primary gap-1"
                          >
                            <Eye className="h-3 w-3" />
                            Details
                          </Button>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          )}

          {/* Pagination Controls */}
          <div className="flex items-center justify-between border-t border-border/50 pt-3 text-xs text-muted-foreground">
            <div>
              Page <span className="font-semibold text-foreground">{page + 1}</span> (showing up to {limit} records)
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(Math.max(0, page - 1))}
                disabled={page === 0 || obsQuery.isLoading}
                className="h-7 text-xs gap-1"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page + 1)}
                disabled={observations.length < limit || obsQuery.isLoading}
                className="h-7 text-xs gap-1"
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Observation Detail Dialog */}
      <ObservationDetailDialog
        observation={selectedObs}
        open={Boolean(selectedObs)}
        onOpenChange={(open) => !open && setSelectedObs(null)}
      />
    </div>
  );
}

