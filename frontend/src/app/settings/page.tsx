"use client";
import { useState } from "react";
import { Save, Eye, EyeOff, Info } from "lucide-react";
import toast from "react-hot-toast";

export default function SettingsPage() {
  const [showSmtpPass, setShowSmtpPass] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    // In a real app, these would be saved to the backend
    toast.success("Settings are configured via .env file — see setup guide");
  };

  return (
    <div className="p-6 max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Settings</h1>
        <p className="text-sm text-[var(--color-text-muted)] mt-0.5">
          Configure via the <code className="text-[var(--color-brand)] text-xs">.env</code> file in your project root
        </p>
      </div>

      {/* .env notice */}
      <div className="rounded-xl p-4 flex gap-3"
        style={{ background: "rgba(59,130,246,0.06)", border: "1px solid rgba(59,130,246,0.15)" }}>
        <Info size={16} className="text-[#60a5fa] flex-shrink-0 mt-0.5" />
        <div className="text-sm text-[var(--color-text-muted)]">
          <p className="font-medium text-[#60a5fa] mb-1">Configuration via Environment Variables</p>
          <p>All API keys and settings are configured in your <code className="text-xs bg-black/30 px-1 py-0.5 rounded">.env</code> file.
            Copy <code className="text-xs bg-black/30 px-1 py-0.5 rounded">.env.example</code> to <code className="text-xs bg-black/30 px-1 py-0.5 rounded">.env</code> and fill in your keys.</p>
        </div>
      </div>

      {/* Config reference */}
      <div className="card divide-y divide-[var(--color-border)]">
        {[
          {
            section: "AI Provider",
            items: [
              { key: "AI_PROVIDER", desc: "anthropic or openai", example: "anthropic" },
              { key: "ANTHROPIC_API_KEY", desc: "Get from console.anthropic.com", example: "sk-ant-..." },
              { key: "OPENAI_API_KEY", desc: "Get from platform.openai.com", example: "sk-..." },
            ],
          },
          {
            section: "Email (SMTP)",
            items: [
              { key: "SMTP_HOST", desc: "Email server hostname", example: "smtp.gmail.com" },
              { key: "SMTP_PORT", desc: "Usually 587 for TLS", example: "587" },
              { key: "SMTP_USER", desc: "Your email address", example: "you@gmail.com" },
              { key: "SMTP_PASSWORD", desc: "Gmail App Password (not your login)", example: "xxxx xxxx xxxx" },
              { key: "SENDER_NAME", desc: "Name shown in outreach emails", example: "Your Name" },
            ],
          },
          {
            section: "Data Sources",
            items: [
              { key: "SERPAPI_KEY", desc: "For Google Maps data (serpapi.com)", example: "abc123..." },
            ],
          },
          {
            section: "Rate Limits",
            items: [
              { key: "MAX_EMAILS_PER_DAY", desc: "Max emails sent per day", example: "100" },
              { key: "SCRAPE_DELAY_SECONDS", desc: "Delay between scrape requests", example: "2.0" },
            ],
          },
        ].map(({ section, items }) => (
          <div key={section} className="p-5">
            <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider mb-3">
              {section}
            </h3>
            <div className="space-y-3">
              {items.map(({ key, desc, example }) => (
                <div key={key} className="flex items-start gap-4">
                  <code
                    className="text-xs font-mono px-2 py-1 rounded flex-shrink-0 w-52"
                    style={{ background: "var(--color-surface-2)", color: "#10b981" }}
                  >
                    {key}
                  </code>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-[var(--color-text-muted)]">{desc}</p>
                    <p className="text-xs text-[var(--color-text-faint)] mt-0.5">e.g. <code>{example}</code></p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="card p-5 space-y-3">
        <h3 className="font-medium text-sm">Gmail App Password Setup</h3>
        <ol className="text-sm text-[var(--color-text-muted)] space-y-1.5 list-decimal list-inside">
          <li>Enable 2-Factor Authentication on your Google account</li>
          <li>Go to Google Account → Security → App Passwords</li>
          <li>Select <em>Mail</em> and <em>Other (custom name)</em></li>
          <li>Name it "LeadForge" and copy the 16-character password</li>
          <li>Paste it as <code className="text-xs text-[#10b981]">SMTP_PASSWORD</code> in your .env</li>
        </ol>
      </div>
    </div>
  );
}
