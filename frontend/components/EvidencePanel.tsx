import type { EvidenceItem } from "@/lib/types";

const SOURCE_LABEL: Record<string, string> = {
  fraud_case: "Historical fraud case",
  risk_policy: "Risk policy",
};

export function EvidencePanel({ items }: { items: EvidenceItem[] }) {
  if (items.length === 0) {
    return <p className="text-sm text-slate-400">No similar cases or policies were retrieved for this transaction.</p>;
  }

  return (
    <div className="space-y-3">
      {items.map((item, i) => (
        <div key={i} className="rounded-lg border border-slate-200 bg-white p-4">
          <div className="mb-1 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              {SOURCE_LABEL[item.source_type] ?? item.source_type}
            </span>
            <span className="text-xs text-slate-400">{Math.round(item.similarity * 100)}% match</span>
          </div>
          <h4 className="text-sm font-semibold text-slate-900">{item.title}</h4>
          <p className="mt-1 text-sm text-slate-600">{item.snippet}</p>
        </div>
      ))}
    </div>
  );
}
