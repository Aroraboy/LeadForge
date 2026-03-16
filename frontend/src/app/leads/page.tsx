"use client";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { leadsApi, campaignsApi, exportApi } from "@/lib/api";
import { Lead, LeadStatus, Campaign } from "@/types";
import { ScoreBadge, StatusBadge } from "@/components/ui/ScoreBadge";
import {
  Search, Filter, Download, Mail, ExternalLink,
  ChevronLeft, ChevronRight, Globe, X, Check,
  AlertCircle, Lightbulb, Star, Phone, MapPin,
} from "lucide-react";
import { format } from "date-fns";
import toast from "react-hot-toast";
import { clsx } from "clsx";

const STATUS_OPTIONS: { value: LeadStatus | ""; label: string }[] = [
  { value: "", label: "All Statuses" },
  { value: "new", label: "New" },
  { value: "qualified", label: "Qualified" },
  { value: "disqualified", label: "Disqualified" },
  { value: "email_sent", label: "Emailed" },
  { value: "replied", label: "Replied" },
];

function LeadDrawer({ lead, onClose }: { lead: Lead; onClose: () => void }) {
  const notes = lead.analysis_notes || {};

  return (
    <div className="fixed inset-y-0 right-0 w-96 z-50 flex flex-col shadow-2xl animate-slide-up"
      style={{ background: "var(--color-surface)", borderLeft: "1px solid var(--color-border)" }}>
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--color-border)]">
        <h3 className="font-semibold text-sm">{lead.business_name}</h3>
        <button onClick={onClose} className="text-[var(--color-text-muted)] hover:text-[var(--color-text)]">
          <X size={16} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        {/* Scores */}
        <div className="grid grid-cols-2 gap-3">
          <div className="card-2 p-3 text-center">
            <p className="text-xs text-[var(--color-text-muted)] mb-1">Lead Score</p>
            <ScoreBadge score={lead.lead_score} size="lg" />
          </div>
          <div className="card-2 p-3 text-center">
            <p className="text-xs text-[var(--color-text-muted)] mb-1">Website</p>
            {lead.has_website
              ? <ScoreBadge score={lead.website_score} size="lg" />
              : <span className="text-xs text-[#ef4444] font-medium">No website</span>
            }
          </div>
        </div>

        {/* Status */}
        <div>
          <p className="text-xs text-[var(--color-text-muted)] mb-1.5">Status</p>
          <StatusBadge status={lead.status} />
        </div>

        {/* Contact */}
        <div className="space-y-2">
          <p className="text-xs font-medium text-[var(--color-text-muted)] uppercase tracking-wider">Contact</p>
          {lead.email && (
            <div className="flex items-center gap-2 text-sm">
              <Mail size={13} className="text-[var(--color-text-faint)]" />
              <span>{lead.email}</span>
              <span className="text-xs text-[var(--color-text-faint)]">
                {Math.round((lead.email_confidence || 0) * 100)}% conf.
              </span>
            </div>
          )}
          {lead.phone && (
            <div className="flex items-center gap-2 text-sm">
              <Phone size={13} className="text-[var(--color-text-faint)]" />
              <span>{lead.phone}</span>
            </div>
          )}
          {lead.address && (
            <div className="flex items-center gap-2 text-sm">
              <MapPin size={13} className="text-[var(--color-text-faint)]" />
              <span className="text-[var(--color-text-muted)]">{lead.address}</span>
            </div>
          )}
          {lead.website && (
            <a
              href={lead.website} target="_blank" rel="noopener noreferrer"
              className="flex items-center gap-2 text-sm text-[var(--color-brand)] hover:underline"
            >
              <Globe size={13} />
              {lead.website.replace(/^https?:\/\//, "")}
              <ExternalLink size={11} />
            </a>
          )}
        </div>

        {/* Rating */}
        {lead.rating && (
          <div className="flex items-center gap-2 text-sm">
            <Star size={13} className="text-[#f59e0b]" fill="#f59e0b" />
            <span>{lead.rating.toFixed(1)}</span>
            <span className="text-[var(--color-text-faint)]">({lead.review_count} reviews)</span>
          </div>
        )}

        {/* AI Summary */}
        {notes.summary && (
          <div className="rounded-lg p-3 text-sm"
            style={{ background: "rgba(16,185,129,0.06)", border: "1px solid rgba(16,185,129,0.12)" }}>
            <p className="font-medium text-[#10b981] text-xs mb-1">AI Pitch Idea</p>
            <p className="text-[var(--color-text-muted)] text-xs leading-relaxed">{notes.summary}</p>
          </div>
        )}

        {/* Issues */}
        {notes.issues && notes.issues.length > 0 && (
          <div>
            <p className="text-xs font-medium text-[var(--color-text-muted)] uppercase tracking-wider mb-2 flex items-center gap-1">
              <AlertCircle size={11} /> Issues Found
            </p>
            <ul className="space-y-1">
              {notes.issues.map((issue: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-xs text-[var(--color-text-muted)]">
                  <X size={10} className="text-[#ef4444] mt-0.5 flex-shrink-0" />
                  {issue}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Opportunities */}
        {notes.opportunities && notes.opportunities.length > 0 && (
          <div>
            <p className="text-xs font-medium text-[var(--color-text-muted)] uppercase tracking-wider mb-2 flex items-center gap-1">
              <Lightbulb size={11} /> Opportunities
            </p>
            <ul className="space-y-1">
              {notes.opportunities.map((opp: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-xs text-[var(--color-text-muted)]">
                  <Check size={10} className="text-[#10b981] mt-0.5 flex-shrink-0" />
                  {opp}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Flags */}
        <div className="grid grid-cols-3 gap-2">
          {[
            { label: "Mobile Friendly", val: notes.is_mobile_friendly },
            { label: "Modern Design", val: notes.has_modern_design },
            { label: "Booking System", val: notes.has_booking_system },
          ].map(({ label, val }) => (
            <div key={label}
              className="rounded-lg p-2 text-center text-xs"
              style={{
                background: val ? "rgba(16,185,129,0.08)" : "rgba(239,68,68,0.08)",
                border: `1px solid ${val ? "rgba(16,185,129,0.15)" : "rgba(239,68,68,0.15)"}`,
              }}
            >
              <div className="mb-1">{val ? "✓" : "✗"}</div>
              <div className="text-[10px] text-[var(--color-text-muted)]">{label}</div>
            </div>
          ))}
        </div>

        <div className="text-xs text-[var(--color-text-faint)]">
          Source: {lead.source} · Added {lead.created_at ? format(new Date(lead.created_at), "MMM d, yyyy") : "—"}
        </div>
      </div>
    </div>
  );
}

export default function LeadsPage() {
  const qc = useQueryClient();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<LeadStatus | "">("");
  const [minScore, setMinScore] = useState("");
  const [hasEmail, setHasEmail] = useState<string>("");
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [showSendModal, setShowSendModal] = useState(false);
  const [selectedCampaign, setSelectedCampaign] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["leads", page, search, status, minScore, hasEmail],
    queryFn: () => leadsApi.list({
      page,
      page_size: 20,
      ...(search && { search }),
      ...(status && { status }),
      ...(minScore && { min_score: parseFloat(minScore) }),
      ...(hasEmail !== "" && { has_email: hasEmail === "yes" }),
    }),
    keepPreviousData: true,
  });

  const { data: campaigns = [] } = useQuery({
    queryKey: ["campaigns"],
    queryFn: campaignsApi.list,
  });

  const sendMutation = useMutation({
    mutationFn: ({ campaignId, leadIds }: { campaignId: string; leadIds: string[] }) =>
      campaignsApi.sendEmails(campaignId, leadIds),
    onSuccess: () => {
      toast.success(`Sending emails to ${selectedIds.size} leads`);
      setShowSendModal(false);
      setSelectedIds(new Set());
      qc.invalidateQueries({ queryKey: ["leads"] });
    },
    onError: () => toast.error("Failed to send emails"),
  });

  const leads: Lead[] = data?.leads || [];
  const total: number = data?.total || 0;
  const totalPages = Math.ceil(total / 20);

  const toggleSelect = (id: string) => {
    const next = new Set(selectedIds);
    next.has(id) ? next.delete(id) : next.add(id);
    setSelectedIds(next);
  };

  const toggleAll = () => {
    if (selectedIds.size === leads.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(leads.map((l) => l.id)));
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Leads</h1>
          <p className="text-sm text-[var(--color-text-muted)] mt-0.5">
            {total.toLocaleString()} total leads
          </p>
        </div>
        <div className="flex items-center gap-2">
          {selectedIds.size > 0 && (
            <button
              className="btn-primary flex items-center gap-2"
              onClick={() => setShowSendModal(true)}
            >
              <Mail size={14} />
              Email {selectedIds.size} leads
            </button>
          )}
          <button
            className="btn-secondary flex items-center gap-2"
            onClick={() => exportApi.csv(status ? { status } : {})}
          >
            <Download size={14} />
            CSV
          </button>
          <button
            className="btn-secondary flex items-center gap-2"
            onClick={() => exportApi.excel(status ? { status } : {})}
          >
            <Download size={14} />
            Excel
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-48">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-faint)]" />
          <input
            className="input pl-8"
            placeholder="Search by name, city, email…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
        <select
          className="input w-40"
          style={{ background: "var(--color-surface-2)" }}
          value={status}
          onChange={(e) => { setStatus(e.target.value as LeadStatus | ""); setPage(1); }}
        >
          {STATUS_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
        <select
          className="input w-40"
          style={{ background: "var(--color-surface-2)" }}
          value={minScore}
          onChange={(e) => { setMinScore(e.target.value); setPage(1); }}
        >
          <option value="">Any Score</option>
          <option value="8">Score ≥ 8</option>
          <option value="6">Score ≥ 6</option>
          <option value="4">Score ≥ 4</option>
        </select>
        <select
          className="input w-40"
          style={{ background: "var(--color-surface-2)" }}
          value={hasEmail}
          onChange={(e) => { setHasEmail(e.target.value); setPage(1); }}
        >
          <option value="">All Leads</option>
          <option value="yes">Has Email</option>
          <option value="no">No Email</option>
        </select>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[var(--color-border)]">
                <th className="px-4 py-3 text-left">
                  <input
                    type="checkbox"
                    checked={selectedIds.size === leads.length && leads.length > 0}
                    onChange={toggleAll}
                    className="rounded"
                  />
                </th>
                {["Business", "City/Type", "Website", "Email", "Lead Score", "Status", "Added"].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium text-[var(--color-text-muted)]">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i} className="border-b border-[var(--color-border)]">
                    {Array.from({ length: 8 }).map((__, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 rounded bg-[var(--color-surface-2)] animate-pulse" />
                      </td>
                    ))}
                  </tr>
                ))
              ) : leads.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-[var(--color-text-faint)]">
                    No leads found. Try adjusting filters or{" "}
                    <a href="/find" className="text-[var(--color-brand)] hover:underline">find new leads</a>.
                  </td>
                </tr>
              ) : (
                leads.map((lead) => (
                  <tr
                    key={lead.id}
                    className={clsx(
                      "table-row cursor-pointer",
                      selectedIds.has(lead.id) && "bg-[rgba(16,185,129,0.04)]"
                    )}
                  >
                    <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                      <input
                        type="checkbox"
                        checked={selectedIds.has(lead.id)}
                        onChange={() => toggleSelect(lead.id)}
                        className="rounded"
                      />
                    </td>
                    <td className="px-4 py-3 font-medium max-w-48 truncate"
                      onClick={() => setSelectedLead(lead)}>
                      {lead.business_name}
                    </td>
                    <td className="px-4 py-3 text-[var(--color-text-muted)] text-xs"
                      onClick={() => setSelectedLead(lead)}>
                      <div>{lead.city}</div>
                      <div className="text-[var(--color-text-faint)]">{lead.business_type}</div>
                    </td>
                    <td className="px-4 py-3" onClick={() => setSelectedLead(lead)}>
                      {lead.website ? (
                        <div className="flex items-center gap-1">
                          <Globe size={12} className="text-[#10b981]" />
                          <span className="text-xs text-[var(--color-text-muted)] max-w-32 truncate">
                            {lead.website.replace(/^https?:\/\//, "")}
                          </span>
                          <ScoreBadge score={lead.website_score} />
                        </div>
                      ) : (
                        <span className="text-xs text-[#ef4444]">No website</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-[var(--color-text-muted)]"
                      onClick={() => setSelectedLead(lead)}>
                      {lead.email ? (
                        <div className="flex items-center gap-1">
                          <Mail size={11} className="text-[var(--color-text-faint)]" />
                          <span className="max-w-36 truncate">{lead.email}</span>
                        </div>
                      ) : "—"}
                    </td>
                    <td className="px-4 py-3" onClick={() => setSelectedLead(lead)}>
                      <ScoreBadge score={lead.lead_score} />
                    </td>
                    <td className="px-4 py-3" onClick={() => setSelectedLead(lead)}>
                      <StatusBadge status={lead.status} />
                    </td>
                    <td className="px-4 py-3 text-xs text-[var(--color-text-faint)]"
                      onClick={() => setSelectedLead(lead)}>
                      {lead.created_at ? format(new Date(lead.created_at), "MMM d") : "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-5 py-3 border-t border-[var(--color-border)]">
            <span className="text-xs text-[var(--color-text-muted)]">
              Page {page} of {totalPages} · {total} total
            </span>
            <div className="flex items-center gap-2">
              <button
                className="btn-secondary py-1 px-2"
                disabled={page <= 1}
                onClick={() => setPage(p => p - 1)}
              >
                <ChevronLeft size={14} />
              </button>
              <button
                className="btn-secondary py-1 px-2"
                disabled={page >= totalPages}
                onClick={() => setPage(p => p + 1)}
              >
                <ChevronRight size={14} />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Lead detail drawer */}
      {selectedLead && (
        <>
          <div
            className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm"
            onClick={() => setSelectedLead(null)}
          />
          <LeadDrawer lead={selectedLead} onClose={() => setSelectedLead(null)} />
        </>
      )}

      {/* Send email modal */}
      {showSendModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/60" onClick={() => setShowSendModal(false)} />
          <div className="relative card p-6 w-full max-w-md space-y-4 z-10">
            <h3 className="font-semibold">Send Campaign Emails</h3>
            <p className="text-sm text-[var(--color-text-muted)]">
              Send emails to <strong className="text-[var(--color-text)]">{selectedIds.size} selected leads</strong> using a campaign template.
            </p>
            <div>
              <label className="label">Select Campaign</label>
              <select
                className="input"
                style={{ background: "var(--color-surface-2)" }}
                value={selectedCampaign}
                onChange={(e) => setSelectedCampaign(e.target.value)}
              >
                <option value="">Choose a campaign…</option>
                {campaigns.map((c: Campaign) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
            {campaigns.length === 0 && (
              <p className="text-xs text-[var(--color-text-faint)]">
                No campaigns yet.{" "}
                <a href="/campaigns" className="text-[var(--color-brand)] hover:underline">Create one first</a>.
              </p>
            )}
            <div className="flex gap-2 justify-end">
              <button className="btn-secondary" onClick={() => setShowSendModal(false)}>Cancel</button>
              <button
                className="btn-primary"
                disabled={!selectedCampaign || sendMutation.isPending}
                onClick={() => sendMutation.mutate({
                  campaignId: selectedCampaign,
                  leadIds: Array.from(selectedIds),
                })}
              >
                {sendMutation.isPending ? "Sending…" : `Send to ${selectedIds.size} leads`}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
