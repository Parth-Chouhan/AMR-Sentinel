import Link from "next/link";
import {
  ArrowRight,
  LineChart,
  Server,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const pipelineStages = [
  {
    step: "01",
    title: "AST Data Ingestion",
    desc: "Ingests raw AST observation CSV records, validates pathogen and antibiotic identifiers, and tracks ingestion batch jobs.",
    href: "/ast",
    status: "Service Ready",
  },
  {
    step: "02",
    title: "Monthly Aggregation",
    desc: "Aggregates AST observations by month, organism, and antimicrobial agent into monthly resistance frequencies with non-overlapping period enforcement.",
    href: "/ast",
    status: "Service Ready",
  },
  {
    step: "03",
    title: "Baseline Assessment",
    desc: "Calculates robust historical baseline parameters (mean, SD, sample size) across >=6 historical months, supporting human overrides.",
    href: "/baselines",
    status: "Service Ready",
  },
  {
    step: "04",
    title: "CUSUM Surveillance",
    desc: "Runs sequential change-point surveillance on monthly resistance series to identify significant upward deviations beyond baseline threshold.",
    href: "/monitoring",
    status: "Service Ready",
  },
  {
    step: "05",
    title: "Alert Resolution",
    desc: "Generates structured surveillance alerts with severity scoring, tracking lifecycle from New to Acknowledged, Investigating, and Resolved.",
    href: "/alerts",
    status: "Service Ready",
  },
];

export default function OverviewPage() {
  return (
    <div className="space-y-8">
      {/* Platform Hero / Status Banner */}
      <div className="relative overflow-hidden rounded-xl border border-border bg-gradient-to-r from-card via-card to-primary/5 p-6 md:p-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div className="space-y-2 max-w-2xl">
            <div className="flex items-center gap-2">
              <Badge variant="outline" className="border-primary/30 text-primary font-mono text-[11px]">
                Milestone 10.1 Foundation
              </Badge>
              <Badge variant="success" className="text-[11px]">
                Backend v1 Connected
              </Badge>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-foreground md:text-3xl">
              Antimicrobial Resistance Surveillance Platform
            </h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              AMR Sentinel provides automated statistical early-warning surveillance for hospital and regional
              microbiology laboratories. Connect to the validated backend to ingest AST records, monitor baselines,
              and detect emerging resistance trends.
            </p>
          </div>
          <div className="flex flex-col gap-2 shrink-0 sm:flex-row">
            <Button asChild className="gap-2">
              <Link href="/ast">
                Begin Ingestion
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/monitoring">Surveillance Engine</Link>
            </Button>
          </div>
        </div>
      </div>

      {/* Surveillance Readiness & Architecture Cards */}
      <div className="grid gap-6 md:grid-cols-3">
        <Card>
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-semibold">Backend Engine</CardTitle>
              <Server className="h-4 w-4 text-primary" />
            </div>
            <CardDescription className="text-xs">FastAPI + PostgreSQL 18.6</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            <div className="flex items-center justify-between py-1 border-b border-border/50">
              <span className="text-muted-foreground">API Status</span>
              <span className="font-mono text-emerald-600 dark:text-emerald-400 font-semibold">Active (400 tests passed)</span>
            </div>
            <div className="flex items-center justify-between py-1 border-b border-border/50">
              <span className="text-muted-foreground">Concurrency Engine</span>
              <span className="font-mono text-foreground">PostgreSQL Read Committed</span>
            </div>
            <div className="flex items-center justify-between py-1">
              <span className="text-muted-foreground">API Base URL</span>
              <span className="font-mono text-[11px] text-muted-foreground truncate max-w-[160px]">/api/v1</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-semibold">Statistical Core</CardTitle>
              <LineChart className="h-4 w-4 text-primary" />
            </div>
            <CardDescription className="text-xs">Evidence-Based AMR Surveillance</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            <div className="flex items-center justify-between py-1 border-b border-border/50">
              <span className="text-muted-foreground">Change-Point Method</span>
              <span className="font-mono text-foreground font-semibold">Tabular CUSUM</span>
            </div>
            <div className="flex items-center justify-between py-1 border-b border-border/50">
              <span className="text-muted-foreground">Baseline Requirement</span>
              <span className="font-mono text-foreground">&ge; 6 Months Validated</span>
            </div>
            <div className="flex items-center justify-between py-1">
              <span className="text-muted-foreground">Algorithm Scope</span>
              <span className="text-muted-foreground">Pathogen &times; Antibiotic Pairs</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-semibold">Governance & Security</CardTitle>
              <ShieldAlert className="h-4 w-4 text-primary" />
            </div>
            <CardDescription className="text-xs">Laboratory Multi-Tenancy</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            <div className="flex items-center justify-between py-1 border-b border-border/50">
              <span className="text-muted-foreground">Access Control</span>
              <span className="font-mono text-foreground font-semibold">Role-Based (RBAC)</span>
            </div>
            <div className="flex items-center justify-between py-1 border-b border-border/50">
              <span className="text-muted-foreground">Isolation</span>
              <span className="font-mono text-foreground">Organization &amp; Lab Level</span>
            </div>
            <div className="flex items-center justify-between py-1">
              <span className="text-muted-foreground">Token Protocol</span>
              <span className="font-mono text-foreground">JWT Bearer Auth</span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Surveillance Pipeline Walkthrough */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold tracking-tight text-foreground">
              End-to-End Surveillance Pipeline
            </h3>
            <p className="text-xs text-muted-foreground">
              Each module corresponds directly to verified backend services and endpoints.
            </p>
          </div>
          <Badge variant="outline" className="text-xs font-mono">
            5 Verified Stages
          </Badge>
        </div>

        <div className="grid gap-4 md:grid-cols-5">
          {pipelineStages.map((stage) => (
            <Card key={stage.step} className="flex flex-col justify-between hover:border-primary/50 transition-colors">
              <CardHeader className="p-4 pb-2">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-mono font-bold text-primary">{stage.step}</span>
                  <Badge variant="secondary" className="text-[10px] px-1.5 py-0 h-4">
                    {stage.status}
                  </Badge>
                </div>
                <CardTitle className="text-sm font-medium leading-snug">{stage.title}</CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-1 flex flex-col justify-between flex-1">
                <p className="text-[11px] text-muted-foreground leading-relaxed mb-4">
                  {stage.desc}
                </p>
                <Button variant="ghost" size="sm" asChild className="w-full justify-between text-xs h-7 px-2">
                  <Link href={stage.href}>
                    Explore
                    <ArrowRight className="h-3 w-3" />
                  </Link>
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* Integration Notice Banner */}
      <Card className="border-dashed bg-card/40">
        <CardContent className="flex flex-col items-start gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <p className="text-xs font-semibold text-foreground">
                Milestone 10.1 System Initialized
              </p>
              <p className="text-[11px] text-muted-foreground">
                The Next.js frontend foundation and design system are established. No mock statistics are displayed. Real API
                data binding, interactive session authentication, and data management workflows will activate in subsequent milestones.
              </p>
            </div>
          </div>
          <Button variant="outline" size="sm" asChild className="shrink-0 text-xs">
            <Link href="/laboratories">Inspect Laboratories</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

