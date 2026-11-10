import { Activity, Play, BarChart3, Clock } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default function MonitoringPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            CUSUM Surveillance Monitoring
          </h2>
          <p className="text-xs text-muted-foreground">
            Execute sequential change-point detection runs and inspect cumulative deviation trajectories.
          </p>
        </div>
        <Badge variant="outline" className="font-mono text-xs w-fit">
          API: /api/v1/monitoring/*
        </Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Play className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Run CUSUM Detection</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Execute sequential surveillance across monthly series against established baselines.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <Activity className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Surveillance Execution Ready for Milestone 10.5
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: POST /api/v1/monitoring/detection-runs
              </p>
            </div>
            <Button disabled className="w-full text-xs">
              Execute Detection Run (Milestone 10.5)
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Clock className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Detection History</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Historical surveillance audit logs, threshold evaluations, and run summaries.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <BarChart3 className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Run Audit History Ready for Milestone 10.5
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: GET /api/v1/monitoring/detection-runs
              </p>
            </div>
            <Button disabled variant="outline" className="w-full text-xs">
              Inspect Run History (Milestone 10.5)
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

