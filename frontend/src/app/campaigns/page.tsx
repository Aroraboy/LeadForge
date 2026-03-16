"use client";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { campaignsApi } from "@/lib/api";
import { Campaign } from "@/types";
import { Plus, Mail, ToggleLeft, ToggleRight, Eye, X } from "lucide-react";
import toast from "react-hot-toast";
import { format } from "date-fns";

const DEFAULT_SUBJECT = "Quick idea for {{business_name}}";
const DEFAULT_BODY = `Hi {{business_name}},

I came across your business online and noticed there might be an opportunity to help you attract more customers through your website.

I specialize in building modern websites and booking systems for local businesses — and I'd love to show you what I could do for you.

Would you be open to a quick 15-minute call this week?

Best,
{{sender_name}}`;

function CampaignCard({ campaign }: { campaign: Campaign }) {
  const qc = useQueryClient();
  const openRate = campaign.total_sent > 0
    ? Math.round((campaign.total_opened / campaign.total_sent) * 100) : 0;
  const replyRate = campaign.total_sent > 0
    ? Math.round((campaign.total_replied / campaign.total_sent) * 100) : 0;

  const toggleMutation = useMutation({
    mutationFn: () => campaignsApi.update(campaign.id, { is_active: !campaign.is_active }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["campaigns"] }),
  });

  return (
    <div className="card p-5 space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-semibold">{campaign.name}</h3>
          <p className="text-xs text-[var(--color-text-muted)] mt-0.5">
            Created {format(new Date(campaign.created_at), "MMM d, yyyy")}
          </p>
        </div>
        <button
          onClick={() => toggleMutation.mutate()}
          className="flex items-center gap-1.5 text-xs"
          style={{ color: campaign.is_active ? "#10b981" : "#94a3b8" }}
        >
          {campaign.is_active
            ? <ToggleRight size={18} />
            : <ToggleLeft size={18} />
          }
          {campaign.is_active ? "Active" : "Paused"}
        </button>
      </div>

      <div className="p-3 rounded-lg text-xs text-[var(--color-text-muted)] font-mono leading-relaxed"
        style={{ background: "var(--color-surface-2)" }}>
        <p className="font-sans font-medium text-[var(--color-text)] mb-1 text-xs">Subject: {campaign.subject_template}</p>
        <p className="line-clamp-2 whitespace-pre-wrap">{campaign.body_template}</p>
      </div>

      <div className="grid grid-cols-4 gap-3">
        {[
          { label: "Sent", value: campaign.total_sent },
          { label: "Opened", value: `${openRate}%` },
          { label: "Replied", value: `${replyRate}%` },
          { label: "Daily Limit", value: campaign.daily_limit },
        ].map(({ label, value }) => (
          <div key={label} className="text-center">
            <p className="text-sm font-semibold font-mono">{value}</p>
            <p className="text-xs text-[var(--color-text-faint)]">{label}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function CreateModal({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const [name, setName] = useState("Website Outreach");
  const [subject, setSubject] = useState(DEFAULT_SUBJECT);
  const [body, setBody] = useState(DEFAULT_BODY);
  const [dailyLimit, setDailyLimit] = useState(50);

  const createMutation = useMutation({
    mutationFn: campaignsApi.create,
    onSuccess: () => {
      toast.success("Campaign created!");
      qc.invalidateQueries({ queryKey: ["campaigns"] });
      onClose();
    },
    onError: () => toast.error("Failed to create campaign"),
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative card p-6 w-full max-w-2xl space-y-4 z-10 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">New Campaign</h3>
          <button onClick={onClose}><X size={16} /></button>
        </div>

        <div>
          <label className="label">Campaign Name</label>
          <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
        </div>

        <div>
          <label className="label">Subject Template</label>
          <input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} />
          <p className="text-xs text-[var(--color-text-faint)] mt-1">
            Use {`{{business_name}}`} for personalization
          </p>
        </div>

        <div>
          <label className="label">Email Body Template</label>
          <textarea
            className="input resize-none"
            rows={10}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            style={{ fontFamily: "var(--font-mono)", fontSize: 13 }}
          />
          <p className="text-xs text-[var(--color-text-faint)] mt-1">
            Variables: {`{{business_name}}`}, {`{{sender_name}}`}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="label">Daily Send Limit</label>
            <input
              className="input"
              type="number"
              min={1}
              max={500}
              value={dailyLimit}
              onChange={(e) => setDailyLimit(Number(e.target.value))}
            />
          </div>
        </div>

        {/* Preview */}
        <div>
          <label className="label">Preview (Example Business)</label>
          <div className="p-4 rounded-lg text-sm"
            style={{ background: "var(--color-surface-2)", border: "1px solid var(--color-border)" }}>
            <p className="font-medium mb-2 text-xs">
              Subject: {subject.replace(/{{business_name}}/g, "Joe's Plumbing")}
            </p>
            <pre className="whitespace-pre-wrap text-xs text-[var(--color-text-muted)] font-sans leading-relaxed">
              {body
                .replace(/{{business_name}}/g, "Joe's Plumbing")
                .replace(/{{sender_name}}/g, "Your Name")
              }
            </pre>
          </div>
        </div>

        <div className="flex gap-2 justify-end">
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button
            className="btn-primary"
            disabled={createMutation.isPending || !name || !subject || !body}
            onClick={() => createMutation.mutate({ name, subject_template: subject, body_template: body, daily_limit: dailyLimit })}
          >
            {createMutation.isPending ? "Creating…" : "Create Campaign"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function CampaignsPage() {
  const [showCreate, setShowCreate] = useState(false);
  const { data: campaigns = [], isLoading } = useQuery({
    queryKey: ["campaigns"],
    queryFn: campaignsApi.list,
  });

  const { data: quota } = useQuery({
    queryKey: ["email-quota"],
    queryFn: campaignsApi.getQuota,
    refetchInterval: 60_000,
  });

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Campaigns</h1>
          <p className="text-sm text-[var(--color-text-muted)] mt-0.5">
            Email outreach templates and tracking
          </p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowCreate(true)}>
          <Plus size={15} />
          New Campaign
        </button>
      </div>

      {/* Quota bar */}
      {quota && (
        <div className="card p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium flex items-center gap-2">
              <Mail size={14} className="text-[var(--color-brand)]" />
              Daily Email Quota
            </span>
            <span className="text-xs text-[var(--color-text-muted)] font-mono">
              {quota.sent_today} / {quota.daily_limit} sent today
            </span>
          </div>
          <div className="h-2 rounded-full overflow-hidden" style={{ background: "var(--color-surface-2)" }}>
            <div
              className="h-full rounded-full transition-all"
              style={{
                width: `${(quota.sent_today / quota.daily_limit) * 100}%`,
                background: quota.sent_today > quota.daily_limit * 0.8 ? "#f59e0b" : "#10b981",
              }}
            />
          </div>
          <p className="text-xs text-[var(--color-text-faint)] mt-1.5">
            {quota.remaining} emails remaining today
          </p>
        </div>
      )}

      {isLoading ? (
        <div className="text-center py-12 text-[var(--color-text-muted)] text-sm">Loading…</div>
      ) : campaigns.length === 0 ? (
        <div className="card p-12 text-center">
          <Mail size={32} className="mx-auto text-[var(--color-text-faint)] mb-4" />
          <h3 className="font-medium mb-2">No campaigns yet</h3>
          <p className="text-sm text-[var(--color-text-muted)] mb-4">
            Create your first email campaign to start reaching out to leads.
          </p>
          <button className="btn-primary mx-auto" onClick={() => setShowCreate(true)}>
            Create Your First Campaign
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {campaigns.map((c: Campaign) => (
            <CampaignCard key={c.id} campaign={c} />
          ))}
        </div>
      )}

      {showCreate && <CreateModal onClose={() => setShowCreate(false)} />}
    </div>
  );
}
