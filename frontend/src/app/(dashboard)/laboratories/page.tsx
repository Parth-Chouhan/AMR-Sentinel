"use client";

import { Building2, Users, Shield, Plus } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/providers/auth-provider";
import { canAdministerLaboratories } from "@/lib/auth/rbac";
import { AccessDenied } from "@/components/auth/access-denied";

export default function LaboratoriesPage() {
  const { user } = useAuth();

  if (user && !canAdministerLaboratories(user)) {
    return (
      <AccessDenied
        title="Laboratory Administration Restricted"
        description="Only Laboratory Directors and Global Administrators may manage laboratory profiles and organization membership."
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            Laboratories & Multi-Tenancy
          </h2>
          <p className="text-xs text-muted-foreground">
            Manage laboratory scopes, multi-tenant isolation, and team RBAC memberships.
          </p>
        </div>
        <Badge variant="outline" className="font-mono text-xs w-fit">
          API: /api/v1/laboratories/*
        </Badge>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">Laboratory Profiles</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Registered microbiological laboratories within your organization.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <Building2 className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Laboratory Directory Ready for Milestone 10.6
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: GET /api/v1/laboratories
              </p>
            </div>
            <Button disabled className="w-full text-xs">
              <Plus className="mr-2 h-3.5 w-3.5" />
              Register Laboratory (Milestone 10.6)
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Users className="h-5 w-5 text-primary" />
              <CardTitle className="text-sm font-semibold">RBAC Memberships</CardTitle>
            </div>
            <CardDescription className="text-xs">
              User role assignments (lab_director, lab_technician, network_epidemiologist).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border border-dashed border-border p-6 text-center">
              <Shield className="mx-auto h-8 w-8 text-muted-foreground/60" />
              <p className="mt-2 text-xs font-medium text-foreground">
                Role Management Ready for Milestone 10.6
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Target endpoint: GET /api/v1/organizations/:id/members
              </p>
            </div>
            <Button disabled variant="outline" className="w-full text-xs">
              Manage Access Permissions (Milestone 10.6)
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
