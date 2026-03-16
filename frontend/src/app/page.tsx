"use client";
import { useQuery } from "@tanstack/react-query";
import { analyticsApi } from "@/lib/api";
import {
  Users, Mail, TrendingUp, Target,
  ArrowUpRight, CheckCircle2, Clock, BarChart3
} from "lucide-react";
import { ScoreBadge, StatusBadge } from "@/components/ui/ScoreBadge";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell
} from "recharts";
import { format } from "date-fns";
import Link from "next/link";

function StatCard({
  label, value, icon: Icon, sub, color = "#10b981"
}: {
  label: string; value: string | number; icon: React.ElementType;
  sub?: string; color?: string;
}) {
  return (
    <div className="card p-5 flex items-start justify-between">
      <div>
        <p className="text-sm text-[var(--color-text-muted)] mb-1">{label}</p>
        <p className="text-2xl font-bold font-mono">{value}</p>
        {sub && <p className="text-xs text-[var(--color-text-faint)] mt-1">{sub}</p>}
      </div>
      <div
        className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0"
        style={{ background: `${color}20`, color }}
      >
        <Icon size={18} />
      </div>
    </div>
  );
}

const SOURCE_COLORS = ["#10b981", "#3b82f6", "#f59e0b", "#8b5cf6"];

export default function DashboardPage() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: analyticsApi.dashboard,
    refetchInterval: 30_000,
  });

  const { data: timeData } = useQuery({
    queryKey: ["leads-over-time"],
    queryFn: analyticsApi.leadsOverTime,
  });

  if (isLoading) {
    return (
      <div className="p-8 flex items-center justify-center h-full">
        <div className="text-[var(--color-text-muted)] text-sm animate-pulse">
          Loading dashboard…
        </div>
      </div>
    );
  }

  const sourceData = Object.entries(stats?.leads_by_source || {}).map(([name, value]) => ({
    name: name === "google_maps" ? "Google Maps"
      : name === "yellowpages" ? "Yellow Pages"
      : name.charAt(0).toUpperCase() + name.slice(1),
    value,
  }));

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Dashboard</h1>
          <p className="text-sm text-[var(--color-text-muted)] mt-0.5">
            {format(new Date(), "EEEE, MMMM d")}
          </p>
        </div>
        <Link href="/find" className="btn-primary flex items-center gap-2">
          <Target size={15} />
          Find New Leads
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Leads"
          value={stats?.total_leads?.toLocaleString() || 0}
          icon={Users}
          sub="All time"
          color="#10b981"
        />
        <StatCard
          label="Qualified"
          value={stats?.qualified_leads?.toLocaleString() || 0}
          icon={CheckCircle2}
          sub={`Score ≥ 6.0`}
          color="#3b82f6"
        />
        <StatCard
          label="Emails Sent"
          value={stats?.emails_sent?.toLocaleString() || 0}
          icon={Mail}
          sub="Total outreach"
          color="#8b5cf6"
        />
        <StatCard
          label="Reply Rate"
          value={`${stats?.conversion_rate || 0}%`}
          icon={TrendingUp}
          sub={`${stats?.emails_replied || 0} replies`}
          color="#f59e0b"
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Area chart */}
        <div className="card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-medium text-sm">Leads Found (Last 30 Days)</h2>
            <BarChart3 size={15} className="text-[var(--color-text-muted)]" />
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={timeData || []}>
              <defs>
                <linearGradient id="brandGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis
                dataKey="date"
                tick={{ fill: "#475569", fontSize: 11 }}
                tickFormatter={(v) => format(new Date(v), "MMM d")}
                tickLine={false} axisLine={false}
              />
              <YAxis
                tick={{ fill: "#475569", fontSize: 11 }}
                tickLine={false} axisLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: "#1a2232", border: "1px solid rgba(255,255,255,0.08)",
                  borderRadius: 8, fontSize: 12,
                }}
                labelFormatter={(v) => format(new Date(v), "MMM d, yyyy")}
              />
              <Area
                type="monotone" dataKey="count" stroke="#10b981"
                strokeWidth={2} fill="url(#brandGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Pie chart */}
        <div className="card p-5">
          <h2 className="font-medium text-sm mb-4">Sources</h2>
          {sourceData.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={160}>
                <PieChart>
                  <Pie
                    data={sourceData} cx="50%" cy="50%"
                    innerRadius={45} outerRadius={70}
                    paddingAngle={3} dataKey="value"
                  >
                    {sourceData.map((_, idx) => (
                      <Cell key={idx} fill={SOURCE_COLORS[idx % SOURCE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "#1a2232",
                      border: "1px solid rgba(255,255,255,0.08)",
                      borderRadius: 8, fontSize: 12,
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="space-y-1.5 mt-2">
                {sourceData.map((d, idx) => (
                  <div key={d.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <div
                        className="w-2 h-2 rounded-full"
                        style={{ background: SOURCE_COLORS[idx % SOURCE_COLORS.length] }}
                      />
                      <span className="text-[var(--color-text-muted)]">{d.name}</span>
                    </div>
                    <span className="font-mono font-medium">{d.value}</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="flex items-center justify-center h-36 text-[var(--color-text-faint)] text-sm">
              No data yet
            </div>
          )}
        </div>
      </div>

      {/* Recent leads */}
      <div className="card">
        <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--color-border)]">
          <h2 className="font-medium text-sm">Recent Leads</h2>
          <Link href="/leads" className="text-xs text-[var(--color-brand)] hover:underline flex items-center gap-1">
            View all <ArrowUpRight size={12} />
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[var(--color-border)]">
                {["Business", "City", "Lead Score", "Status", "Found"].map((h) => (
                  <th key={h} className="text-left px-5 py-3 text-xs font-medium text-[var(--color-text-muted)]">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(stats?.recent_activity || []).map((lead) => (
                <tr key={lead.id} className="table-row">
                  <td className="px-5 py-3 font-medium">{lead.business_name}</td>
                  <td className="px-5 py-3 text-[var(--color-text-muted)]">{lead.city || "—"}</td>
                  <td className="px-5 py-3">
                    <ScoreBadge score={lead.lead_score} />
                  </td>
                  <td className="px-5 py-3">
                    <StatusBadge status={lead.status} />
                  </td>
                  <td className="px-5 py-3 text-[var(--color-text-faint)] text-xs">
                    {lead.created_at ? format(new Date(lead.created_at), "MMM d, HH:mm") : "—"}
                  </td>
                </tr>
              ))}
              {!stats?.recent_activity?.length && (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-[var(--color-text-faint)] text-sm">
                    No leads yet — <Link href="/find" className="text-[var(--color-brand)] hover:underline">find your first leads</Link>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Avg score card */}
      <div className="card p-5 flex items-center gap-4">
        <div
          className="w-14 h-14 rounded-2xl flex items-center justify-center font-mono font-bold text-xl flex-shrink-0"
          style={{
            background: "rgba(16,185,129,0.15)",
            color: "#10b981",
            border: "1px solid rgba(16,185,129,0.25)",
          }}
        >
          {stats?.avg_lead_score?.toFixed(1) || "0.0"}
        </div>
        <div>
          <p className="font-medium text-sm">Average Lead Score</p>
          <p className="text-xs text-[var(--color-text-muted)] mt-0.5">
            Across all {stats?.total_leads || 0} leads in your database.
            Scores ≥ 6 are qualified for outreach.
          </p>
        </div>
      </div>
    </div>
  );
}
