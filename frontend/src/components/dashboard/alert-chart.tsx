"use client";

import * as React from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from "recharts";

interface AlertChartProps {
  newCount: number;
  acknowledgedCount: number;
  investigatingCount: number;
  resolvedCount: number;
}

const BAR_COLORS: Record<string, string> = {
  New: "#f43f5e",           // Rose 500 (critical/new)
  Acknowledged: "#3b82f6",  // Blue 500
  Investigating: "#f59e0b", // Amber 500
  Resolved: "#10b981",      // Emerald 500
};

export function AlertChart({
  newCount,
  acknowledgedCount,
  investigatingCount,
  resolvedCount,
}: AlertChartProps) {
  const total = newCount + acknowledgedCount + investigatingCount + resolvedCount;

  const data = React.useMemo(() => [
    { status: "New", count: newCount },
    { status: "Acknowledged", count: acknowledgedCount },
    { status: "Investigating", count: investigatingCount },
    { status: "Resolved", count: resolvedCount },
  ], [newCount, acknowledgedCount, investigatingCount, resolvedCount]);

  if (total === 0) {
    return (
      <div className="flex h-44 w-full flex-col items-center justify-center rounded-lg border border-dashed border-border/70 p-4 text-center">
        <p className="text-xs font-medium text-foreground">Zero Active Alerts</p>
        <p className="text-[11px] text-muted-foreground mt-1 max-w-[220px]">
          No cumulative sum threshold exceedances detected for this facility.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="h-44 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 5, right: 20, left: 20, bottom: 5 }}>
            <XAxis type="number" allowDecimals={false} tick={{ fontSize: 10 }} />
            <YAxis
              type="category"
              dataKey="status"
              tick={{ fontSize: 10 }}
              width={75}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const item = payload[0];
                  return (
                    <div className="rounded-md border border-border bg-popover px-2.5 py-1.5 text-xs shadow-md">
                      <p className="font-semibold text-popover-foreground">{item.payload.status}</p>
                      <p className="text-muted-foreground font-mono">{item.value} alert{Number(item.value) > 1 ? "s" : ""}</p>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Bar dataKey="count" radius={[0, 4, 4, 0]}>
              {data.map((entry) => (
                <Cell key={`bar-${entry.status}`} fill={BAR_COLORS[entry.status]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Legend & Breakdown */}
      <div className="grid grid-cols-4 gap-1 border-t border-border/50 pt-2 text-center text-xs">
        <div>
          <span className="text-[10px] text-muted-foreground">New</span>
          <p className="text-xs font-semibold text-rose-600 dark:text-rose-400 font-mono">{newCount}</p>
        </div>
        <div>
          <span className="text-[10px] text-muted-foreground">Ack</span>
          <p className="text-xs font-semibold text-blue-600 dark:text-blue-400 font-mono">{acknowledgedCount}</p>
        </div>
        <div>
          <span className="text-[10px] text-muted-foreground">Investig.</span>
          <p className="text-xs font-semibold text-amber-600 dark:text-amber-400 font-mono">{investigatingCount}</p>
        </div>
        <div>
          <span className="text-[10px] text-muted-foreground">Resolved</span>
          <p className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 font-mono">{resolvedCount}</p>
        </div>
      </div>
    </div>
  );
}

