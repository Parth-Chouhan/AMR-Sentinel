"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Database,
  Scale,
  Activity,
  Bell,
  Building2,
  Settings,
  ShieldCheck,
  ChevronRight,
  ShieldAlert,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/providers/auth-provider";
import { UserRole } from "@/types/api";

interface NavItem {
  title: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
  exact?: boolean;
  requiredRoles?: UserRole[];
}

const navItems: NavItem[] = [
  {
    title: "Overview",
    href: "/",
    icon: LayoutDashboard,
    exact: true,
  },
  {
    title: "AST Data & Ingestion",
    href: "/ast",
    icon: Database,
  },
  {
    title: "Baselines",
    href: "/baselines",
    icon: Scale,
  },
  {
    title: "CUSUM Monitoring",
    href: "/monitoring",
    icon: Activity,
  },
  {
    title: "Alerts",
    href: "/alerts",
    icon: Bell,
  },
  {
    title: "Laboratories",
    href: "/laboratories",
    icon: Building2,
    requiredRoles: [UserRole.GLOBAL_ADMIN, UserRole.LAB_DIRECTOR],
  },
  {
    title: "Settings",
    href: "/settings",
    icon: Settings,
    requiredRoles: [UserRole.GLOBAL_ADMIN, UserRole.LAB_DIRECTOR],
  },
];

export function Sidebar({ className }: { className?: string }) {
  const pathname = usePathname();
  const { user } = useAuth();

  return (
    <aside
      className={cn(
        "flex h-screen w-64 flex-col border-r border-border bg-card/60 backdrop-blur-sm transition-all",
        className
      )}
    >
      {/* Brand / Logo */}
      <div className="flex h-16 items-center gap-3 border-b border-border px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div className="flex flex-col">
          <span className="text-sm font-semibold tracking-tight text-foreground">
            AMR Sentinel
          </span>
          <span className="text-[10px] font-mono tracking-wider text-muted-foreground uppercase">
            Surveillance Core
          </span>
        </div>
      </div>

      {/* Navigation Links */}
      <div className="flex-1 overflow-y-auto px-3 py-4">
        <div className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
          Surveillance
        </div>
        <nav className="space-y-1">
          {navItems.map((item) => {
            const isActive = item.exact
              ? pathname === item.href
              : pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
            const Icon = item.icon;

            // Check if user has required role (if restricted)
            const isRestricted =
              item.requiredRoles &&
              user &&
              !item.requiredRoles.includes(user.role as UserRole);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "group flex items-center justify-between rounded-md px-3 py-2 text-xs font-medium transition-colors",
                  isActive
                    ? "bg-primary/10 text-primary font-semibold"
                    : isRestricted
                    ? "text-muted-foreground/60 hover:bg-accent/50"
                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                )}
              >
                <div className="flex items-center gap-3">
                  <Icon
                    className={cn(
                      "h-4 w-4 shrink-0 transition-colors",
                      isActive
                        ? "text-primary"
                        : isRestricted
                        ? "text-muted-foreground/50"
                        : "text-muted-foreground group-hover:text-accent-foreground"
                    )}
                  />
                  <span>{item.title}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  {isRestricted && (
                    <ShieldAlert className="h-3 w-3 text-muted-foreground/50" />
                  )}
                  {item.badge && (
                    <Badge variant="secondary" className="text-[10px] px-1.5 py-0 h-4">
                      {item.badge}
                    </Badge>
                  )}
                  {isActive && <ChevronRight className="h-3.5 w-3.5 text-primary opacity-80" />}
                </div>
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Footer / System Status */}
      <div className="border-t border-border p-4 space-y-2">
        <div className="rounded-lg border border-border/80 bg-background/50 p-3">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="text-muted-foreground">Role Scope</span>
            <span className="font-mono text-[10px] font-semibold text-primary">
              {user?.role || "GUEST"}
            </span>
          </div>
          <div className="mt-1 text-[10px] text-muted-foreground font-mono truncate">
            Org: {user?.organization_id ? `${user.organization_id.slice(0, 8)}...` : "None"}
          </div>
        </div>
      </div>
    </aside>
  );
}
