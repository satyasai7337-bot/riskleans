function tierFor(score: number | null): { label: string; classes: string } {
  if (score === null) return { label: "Not yet scored", classes: "bg-slate-100 text-slate-600" };
  if (score >= 75) return { label: `${score} · High`, classes: "bg-red-100 text-red-700" };
  if (score >= 40) return { label: `${score} · Medium`, classes: "bg-amber-100 text-amber-700" };
  return { label: `${score} · Low`, classes: "bg-green-100 text-green-700" };
}

export function RiskBadge({ score }: { score: number | null }) {
  const { label, classes } = tierFor(score);
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${classes}`}>
      {label}
    </span>
  );
}

const ACTION_LABELS: Record<string, { label: string; classes: string }> = {
  approve: { label: "Approve", classes: "bg-green-100 text-green-700" },
  verify: { label: "Verify", classes: "bg-amber-100 text-amber-700" },
  hold: { label: "Hold + Review", classes: "bg-red-100 text-red-700" },
};

export function ActionBadge({ action }: { action: string | null }) {
  if (!action) return <span className="text-xs text-slate-400">—</span>;
  const cfg = ACTION_LABELS[action] ?? { label: action, classes: "bg-slate-100 text-slate-600" };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${cfg.classes}`}>
      {cfg.label}
    </span>
  );
}
