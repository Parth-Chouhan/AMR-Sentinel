"use client";

import { Sliders, Database } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { apiClient } from "@/lib/api/client";
import { canAdministerLaboratories } from "@/lib/auth/rbac";
import { AccessDenied } from "@/components/auth/access-denied";

export default function SettingsPage() {
  const { user } = useAuth();

  if (user && !canAdministerLaboratories(user)) {
    return (
      <AccessDenied
        title="Settings Restricted"
        description="Only Laboratory Directors and Global Administrators may configure system algorithm defaults and surveillance settings."
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            System & Surveillance Settings
          </h2>
          <p className="text-xs text-muted-foreground">
            Surveillance parameters, API endpoints, and session configuration.
          </p>
        </div>
        <Badge variant="outline" className="font-mono text-xs w-fit">
          Environment: {process.env.NODE_ENV === "production" ? "Production" : "Local Dev"}
        </Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Sliders className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Algorithm Defaults</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Default statistical thresholds for CUSUM surveillance runs.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="flex justify-between py-1.5 border-b border-border/50">
              <span className="text-muted-foreground">Reference Value (k)</span>
              <span className="font-mono font-medium">0.5 &times; &sigma;</span>
            </div>
            <div className="flex justify-between py-1.5 border-b border-border/50">
              <span className="text-muted-foreground">Decision Interval (h)</span>
              <span className="font-mono font-medium">4.0 &times; &sigma;</span>
            </div>
            <div className="flex justify-between py-1.5 border-b border-border/50">
              <span className="text-muted-foreground">Minimum Baseline History</span>
              <span className="font-mono font-medium">&ge; 6 monthly periods</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-muted-foreground">Minimum Monthly Isolates</span>
              <span className="font-mono font-medium">&ge; 10 observations</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Database className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">API Connectivity</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Active configuration loaded from client environment.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="flex justify-between py-1.5 border-b border-border/50">
              <span className="text-muted-foreground">Target API Base URL</span>
              <span className="font-mono font-medium">{apiClient.getBaseUrl()}</span>
            </div>
            <div className="flex justify-between py-1.5 border-b border-border/50">
              <span className="text-muted-foreground">API Version Prefix</span>
              <span className="font-mono font-medium">/api/v1</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-muted-foreground">Active Session</span>
              <span className="font-mono text-emerald-600 dark:text-emerald-400 font-medium">
                {user ? "Authenticated" : "Unauthenticated"}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
