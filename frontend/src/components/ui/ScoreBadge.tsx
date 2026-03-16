import { clsx } from "clsx";

interface ScoreBadgeProps {
  score?: number | null;
  size?: "sm" | "md" | "lg";
  label?: string;
}

function getScoreColor(score: number) {
  if (score >= 8) return { bg: "rgba(16,185,129,0.15)", text: "#10b981", border: "rgba(16,185,129,0.3)" };
  if (score >= 6) return { bg: "rgba(245,158,11,0.15)", text: "#f59e0b", border: "rgba(245,158,11,0.3)" };
  if (score >= 4) return { bg: "rgba(249,115,22,0.15)", text: "#f97316", border: "rgba(249,115,22,0.3)" };
  return { bg: "rgba(239,68,68,0.15)", text: "#ef4444", border: "rgba(239,68,68,0.3)" };
}

export function ScoreBadge({ score, size = "md", label }: ScoreBadgeProps) {
  if (score === undefined || score === null) {
    return (
      <span className="text-xs text-[var(--color-text-faint)]">—</span>
    );
  }

  const colors = getScoreColor(score);
  const sizeClass = size === "sm" ? "text-xs px-1.5 py-0.5" : size === "lg" ? "text-base px-3 py-1" : "text-xs px-2 py-1";

  return (
    <span
      className={clsx("inline-flex items-center gap-1 rounded-full font-mono font-semibold", sizeClass)}
      style={{
        background: colors.bg,
        color: colors.text,
        border: `1px solid ${colors.border}`,
      }}
    >
      {label && <span className="font-sans font-medium text-[10px] opacity-75">{label}</span>}
      {score.toFixed(1)}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const configs: Record<string, { bg: string; text: string; label: string }> = {
    new:          { bg: "rgba(148,163,184,0.1)", text: "#94a3b8", label: "New" },
    analyzing:    { bg: "rgba(59,130,246,0.15)", text: "#60a5fa", label: "Analyzing" },
    qualified:    { bg: "rgba(16,185,129,0.15)", text: "#10b981", label: "Qualified" },
    disqualified: { bg: "rgba(239,68,68,0.1)",   text: "#f87171", label: "Disqualified" },
    email_sent:   { bg: "rgba(139,92,246,0.15)", text: "#a78bfa", label: "Emailed" },
    replied:      { bg: "rgba(16,185,129,0.2)",  text: "#34d399", label: "Replied ✓" },
    converted:    { bg: "rgba(245,158,11,0.2)",  text: "#fbbf24", label: "Converted 🎉" },
  };

  const cfg = configs[status] || configs.new;

  return (
    <span
      className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium"
      style={{ background: cfg.bg, color: cfg.text }}
    >
      {cfg.label}
    </span>
  );
}
