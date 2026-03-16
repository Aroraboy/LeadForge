"use client";
import { useQuery } from "@tanstack/react-query";
import { analyticsApi } from "@/lib/api";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend
} from "recharts";
import { format } from "date-fns";

const COLORS = ["#10b981", "#3b82f6", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];

const STATUS_LABELS: Record<string, string> = {
  new: "New", analyzing: "Analyzing", qualified: "Qualified",
  disqualified: "Disqualified", email_sent: "Emailed",
  replied: "Replied", converted: "Converted",
};

export default function AnalyticsPage() {
  const { data: stats } = useQuery({ queryKey: ["dashboard"], queryFn: analyticsApi.dashboard });
  const { data: timeData = [] } = useQuery({ queryKey: ["leads-over-time"], queryFn: analyticsApi.leadsOverTime });

  const statusData = Object.entries(stats?.leads_by_status || {}).map(([k, v]) => ({
    name: STATUS_LABELS[k] || k,
    value: v as number,
  }));

  const sourceData = Object.entries(stats?.leads_by_source || {}).map(([k, v]) => ({
    name: k === "google_maps" ? "Google Maps" : k === "yellowpages" ? "Yellow Pages" : k.charAt(0).toUpperCase() + k.slice(1),
    value: v as number,
  }));

  const funnelData = [
    { name: "Found", value: stats?.total_leads || 0 },
    { name: "Qualified", value: stats?.qualified_leads || 0 },
    { name: "Emailed", value: stats?.emails_sent || 0 },
    { name: "Replied", value: stats?.emails_replied || 0 },
  ];

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Analytics</h1>
        <p className="text-sm text-[var(--color-text-muted)] mt-0.5">Pipeline performance overview</p>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Leads", value: stats?.total_leads || 0 },
          { label: "Avg Lead Score", value: `${stats?.avg_lead_score || 0}/10` },
          { label: "Email Open Rate", value: "—" },
          { label: "Reply Rate", value: `${stats?.conversion_rate || 0}%` },
        ].map(({ label, value }) => (
          <div key={label} className="card p-4 text-center">
            <p className="text-2xl font-bold font-mono">{value}</p>
            <p className="text-xs text-[var(--color-text-muted)] mt-1">{label}</p>
          </div>
        ))}
      </div>

      {/* Leads over time */}
      <div className="card p-5">
        <h2 className="font-medium text-sm mb-4">Leads Found — Last 30 Days</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={timeData}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
            <XAxis
              dataKey="date"
              tick={{ fill: "#475569", fontSize: 11 }}
              tickFormatter={(v) => format(new Date(v), "MMM d")}
              tickLine={false} axisLine={false}
            />
            <YAxis tick={{ fill: "#475569", fontSize: 11 }} tickLine={false} axisLine={false} />
            <Tooltip
              contentStyle={{ background: "#1a2232", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 8, fontSize: 12 }}
              labelFormatter={(v) => format(new Date(v), "MMM d, yyyy")}
            />
            <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Funnel */}
        <div className="card p-5">
          <h2 className="font-medium text-sm mb-4">Lead Funnel</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={funnelData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis type="number" tick={{ fill: "#475569", fontSize: 11 }} tickLine={false} axisLine={false} />
              <YAxis dataKey="name" type="category" tick={{ fill: "#94a3b8", fontSize: 12 }} width={70} tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{ background: "#1a2232", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 8, fontSize: 12 }}
              />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {funnelData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Lead Status Pie */}
        <div className="card p-5">
          <h2 className="font-medium text-sm mb-4">Leads by Status</h2>
          {statusData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={statusData} cx="50%" cy="50%"
                  outerRadius={80} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  labelLine={false}
                >
                  {statusData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ background: "#1a2232", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 8, fontSize: 12 }}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-48 text-[var(--color-text-faint)] text-sm">No data yet</div>
          )}
        </div>
      </div>

      {/* Source breakdown */}
      {sourceData.length > 0 && (
        <div className="card p-5">
          <h2 className="font-medium text-sm mb-4">Leads by Source</h2>
          <div className="flex flex-wrap gap-4">
            {sourceData.map((s, i) => (
              <div key={s.name} className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-sm" style={{ background: COLORS[i % COLORS.length] }} />
                <span className="text-sm text-[var(--color-text-muted)]">{s.name}</span>
                <span className="font-mono font-medium text-sm">{s.value}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
