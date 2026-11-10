"use client";

import * as React from "react";
import { usePathname } from "next/navigation";
import { User, Shield } from "lucide-react";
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

export function Header() {
  const pathname = usePathname();

  const currentRouteName =
    routeNames[pathname] ||
    Object.keys(routeNames)
      .filter((k) => k !== "/" && pathname.startsWith(k))
      .map((k) => routeNames[k])[0] ||
    "Surveillance Platform";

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
                <span className="text-xs font-medium leading-none">Researcher</span>
                <span className="text-[10px] text-muted-foreground leading-tight mt-0.5">Lab Analyst</span>
              </div>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="flex items-center gap-2 font-normal">
              <Shield className="h-4 w-4 text-primary" />
              <div>
                <p className="text-xs font-semibold">Authorized Session</p>
                <p className="text-[10px] text-muted-foreground font-mono">RBAC: lab_analyst</p>
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="text-xs">Laboratory Profile</DropdownMenuItem>
            <DropdownMenuItem className="text-xs">Security & Tokens</DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="text-xs text-destructive">
              Sign Out (Milestone 10.2)
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}

