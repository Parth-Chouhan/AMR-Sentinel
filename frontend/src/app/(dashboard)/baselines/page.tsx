import { Scale, CheckCircle2, History, AlertCircle } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default function BaselinesPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            Statistical Baselines
          </h2>
          <p className="text-xs text-muted-foreground">
            Baseline mean, standard deviation, and sample size assessments with expert override governance.
          </p>
        </div>
        <Badge variant="outline" className="font-mono text-xs w-fit">
          API: /api/v1/baselines/*
        </Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Scale className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Active Baseline Assessment</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Baseline parameters evaluated against historical monthly resistance records (&ge; 6 months).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <CheckCircle2 className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Baseline Table Ready for Milestone 10.4
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: GET /api/v1/baselines/assessments
              </p>
            </div>
            <Button disabled className="w-full text-xs">
              Assess Baseline (Milestone 10.4)
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <History className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Override Governance & Audit</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Manual baseline override history with clinical justification tracking.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <AlertCircle className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Override Auditing Ready for Milestone 10.4
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: POST /api/v1/baselines/assessments/:id/override
              </p>
            </div>
            <Button disabled variant="outline" className="w-full text-xs">
              Override Parameters (Milestone 10.4)
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

