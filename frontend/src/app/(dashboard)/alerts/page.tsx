import { Bell, ShieldAlert, CheckCircle, Filter } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default function AlertsPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            Surveillance Alerts
          </h2>
          <p className="text-xs text-muted-foreground">
            Review resistance anomalies, update investigation status, and track clinical resolution.
          </p>
        </div>
        <Badge variant="outline" className="font-mono text-xs w-fit">
          API: /api/v1/alerts/*
        </Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Active Resistance Alerts</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Alerts triggered when cumulative sum exceeds decision interval h.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <Bell className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Alert Inbox Ready for Milestone 10.5
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: GET /api/v1/alerts
              </p>
            </div>
            <Button disabled className="w-full text-xs">
              Filter Active Alerts (Milestone 10.5)
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <CheckCircle className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Lifecycle Management</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Transitions: new &rarr; acknowledged &rarr; investigating &rarr; resolved.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <Filter className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Status Resolution Workflow Ready for Milestone 10.5
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: PATCH /api/v1/alerts/:id/status
              </p>
            </div>
            <Button disabled variant="outline" className="w-full text-xs">
              Manage Alert States (Milestone 10.5)
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

