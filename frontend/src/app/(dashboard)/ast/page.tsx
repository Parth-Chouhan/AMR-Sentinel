import { Database, UploadCloud, ListFilter } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default function AstPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            AST Observations & Ingestion
          </h2>
          <p className="text-xs text-muted-foreground">
            Upload CSV datasets, track asynchronous ingestion jobs, and review monthly aggregated records.
          </p>
        </div>
        <Badge variant="outline" className="font-mono text-xs w-fit">
          API: /api/v1/ast/*
        </Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <UploadCloud className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Dataset Ingestion</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Multipart CSV upload with row-level validation and deduplication hashing.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <UploadCloud className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                CSV Ingestion Ready for Milestone 10.3
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: POST /api/v1/ast/observations/upload
              </p>
            </div>
            <Button disabled className="w-full text-xs">
              Upload AST CSV (Connects in Milestone 10.3)
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ListFilter className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Monthly Aggregations</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Pathogen and antibiotic resistance series calculated across monthly periods.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <Database className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Aggregated Records Table Ready for Milestone 10.3
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: GET /api/v1/ast/monthly-aggregates
              </p>
            </div>
            <Button disabled variant="outline" className="w-full text-xs">
              Compute Monthly Aggregates (Milestone 10.3)
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

