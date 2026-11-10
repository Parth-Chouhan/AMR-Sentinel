"use client";

import * as React from "react";
import { usePathname } from "next/navigation";
import { User, Shield, LogOut, CheckCircle } from "lucide-react";
import { ThemeToggle } from "./theme-toggle";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/providers/auth-provider";
import { UserRole } from "@/types/api";

const routeNames: Record<string, string> = {
  "/": "Overview",
  "/ast": "AST Data & Ingestion",
  "/baselines": "Statistical Baselines",
  "/monitoring": "CUSUM Surveillance Monitoring",
  "/alerts": "Alerts & Discrepancies",
  "/laboratories": "Laboratories & Organizations",
  "/settings": "System Settings",
  "/login": "Authentication",
};

const roleLabels: Record<string, string> = {
  [UserRole.GLOBAL_ADMIN]: "Global Admin",
  [UserRole.NETWORK_EPIDEMIOLOGIST]: "Epidemiologist",
  [UserRole.LAB_DIRECTOR]: "Lab Director",
  [UserRole.LAB_TECHNICIAN]: "Lab Technician",
};

export function Header() {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  const currentRouteName =
    routeNames[pathname] ||
    Object.keys(routeNames)
      .filter((k) => k !== "/" && pathname.startsWith(k))
      .map((k) => routeNames[k])[0] ||
    "Surveillance Platform";

  const userRoleDisplay = (user && roleLabels[user.role]) || user?.role || "Authorized User";

  return (
    <header className="flex h-16 w-full items-center justify-between border-b border-border bg-card/60 px-6 backdrop-blur-sm">
      {/* Breadcrumb / Title Area */}
      <div className="flex items-center gap-3">
        <h1 className="text-sm font-semibold text-foreground tracking-tight">
          {currentRouteName}
        </h1>
        <div className="h-4 w-px bg-border" />
        <Badge variant="outline" className="text-[11px] font-mono text-muted-foreground border-border">
          Research Environment
        </Badge>
      </div>

      {/* Action & User Area */}
      <div className="flex items-center gap-3">
        <ThemeToggle />

        <div className="h-4 w-px bg-border" />

        {/* Profile Dropdown */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="sm" className="flex items-center gap-2 pl-2 pr-3">
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-primary/10 text-primary border border-primary/20">
                <User className="h-3.5 w-3.5" />
              </div>
              <div className="hidden sm:flex flex-col text-left">
                <span className="text-xs font-medium leading-none truncate max-w-[120px]">
                  {user?.full_name || "Authorized User"}
                </span>
                <span className="text-[10px] text-muted-foreground leading-tight mt-0.5">
                  {userRoleDisplay}
                </span>
              </div>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-64">
            <DropdownMenuLabel className="flex items-start gap-2.5 font-normal p-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary mt-0.5">
                <Shield className="h-4 w-4" />
              </div>
              <div className="space-y-0.5 overflow-hidden">
                <p className="text-xs font-semibold text-foreground truncate">{user?.full_name}</p>
                <p className="text-[11px] text-muted-foreground truncate">{user?.email}</p>
                <div className="flex items-center gap-1.5 pt-1">
                  <Badge variant="secondary" className="text-[10px] px-1.5 py-0 h-4 font-mono">
                    {userRoleDisplay}
                  </Badge>
                  {user?.is_active && (
                    <span className="flex items-center gap-1 text-[10px] text-emerald-600 dark:text-emerald-400">
                      <CheckCircle className="h-3 w-3" />
                      Active
                    </span>
                  )}
                </div>
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <div className="px-3 py-2 text-[11px] text-muted-foreground">
              <span className="font-medium text-foreground">Assigned Labs: </span>
              {user?.memberships?.length ? `${user.memberships.length} active` : "None"}
            </div>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              className="text-xs text-destructive focus:bg-destructive/10 focus:text-destructive cursor-pointer gap-2"
              onClick={() => logout()}
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
