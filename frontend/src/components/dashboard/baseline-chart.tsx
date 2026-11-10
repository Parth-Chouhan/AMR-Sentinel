"use client";

import * as React from "react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from "recharts";
import { BaselineEligibilityStatus } from "@/types/api";

interface BaselineChartProps {
  accepted: number;
  review: number;
  rejected: number;
}

const COLORS = {
  [BaselineEligibilityStatus.ACCEPTED]: "#10b981", // Emerald 500
  [BaselineEligibilityStatus.REVIEW]: "#f59e0b",   // Amber 500
  [BaselineEligibilityStatus.REJECTED]: "#f43f5e", // Rose 500
};

export function BaselineChart({ accepted, review, rejected }: BaselineChartProps) {
  const total = accepted + review + rejected;

  const data = React.useMemo(() => [
    { name: "Accepted (Qualified)", value: accepted, status: BaselineEligibilityStatus.ACCEPTED },
    { name: "Review (Flagged)", value: review, status: BaselineEligibilityStatus.REVIEW },
    { name: "Rejected (Disqualified)", value: rejected, status: BaselineEligibilityStatus.REJECTED },
  ].filter((d) => d.value > 0), [accepted, review, rejected]);

  if (total === 0) {
    return (
      <div className="flex h-44 w-full flex-col items-center justify-center rounded-lg border border-dashed border-border/70 p-4 text-center">
        <p className="text-xs font-medium text-foreground">No Baseline Assessments</p>
        <p className="text-[11px] text-muted-foreground mt-1 max-w-[220px]">
          Run baseline assessments on monthly aggregate series to evaluate stability.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="h-44 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={38}
              outerRadius={65}
              paddingAngle={4}
              dataKey="value"
            >
              {data.map((entry) => (
                <Cell key={`cell-${entry.status}`} fill={COLORS[entry.status]} />
              ))}
            </Pie>
            <Tooltip
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const item = payload[0];
                  const pct = ((Number(item.value) / total) * 100).toFixed(1);
                  return (
                    <div className="rounded-md border border-border bg-popover px-2.5 py-1.5 text-xs shadow-md">
                      <p className="font-semibold text-popover-foreground">{item.name}</p>
                      <p className="text-muted-foreground font-mono">
                        {item.value} pair{Number(item.value) > 1 ? "s" : ""} ({pct}%)
                      </p>
                    </div>
                  );
                }
                return null;
              }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* Legend & Breakdown */}
      <div className="grid grid-cols-3 gap-2 border-t border-border/50 pt-2 text-center text-xs">
        <div className="flex flex-col">
          <span className="inline-flex items-center justify-center gap-1 text-[11px] font-medium text-emerald-600 dark:text-emerald-400">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            Accepted
          </span>
          <span className="text-sm font-semibold text-foreground font-mono">{accepted}</span>
        </div>
        <div className="flex flex-col">
          <span className="inline-flex items-center justify-center gap-1 text-[11px] font-medium text-amber-600 dark:text-amber-400">
            <span className="h-2 w-2 rounded-full bg-amber-500" />
            Review
          </span>
          <span className="text-sm font-semibold text-foreground font-mono">{review}</span>
        </div>
        <div className="flex flex-col">
          <span className="inline-flex items-center justify-center gap-1 text-[11px] font-medium text-rose-600 dark:text-rose-400">
            <span className="h-2 w-2 rounded-full bg-rose-500" />
            Rejected
          </span>
          <span className="text-sm font-semibold text-foreground font-mono">{rejected}</span>
        </div>
      </div>
    </div>
  );
}

