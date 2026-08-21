import type { InvestigationRecord } from "@/lib/types";
import { ActionBadge, RiskBadge } from "./RiskBadge";

function Step({ title, active, children }: { title: string; active: boolean; children: React.ReactNode }) {
  return (
    <div className="relative pl-8">
      <span
        className={`absolute left-0 top-1 flex h-5 w-5 items-center justify-center rounded-full text-[10px] font-bold text-white ${
          active ? "bg-slate-900" : "bg-slate-300"
        }`}
      >
        {active ? "✓" : "–"}
      </span>
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      <div className="mt-1 text-sm text-slate-600">{children}</div>
    </div>
  );
}

export function AgentTimeline({ record }: { record: InvestigationRecord }) {
  const investigated = record.investigation_narrative !== null;

  return (
    <div className="space-y-6 border-l border-slate-200 pl-2">
      <Step title="1. Risk Scoring Agent" active>
        <div className="mb-2 flex items-center gap-2">
          <RiskBadge score={record.risk_score} />
        </div>
        {record.risk_flags.length > 0 ? (
          <ul className="list-inside list-disc space-y-0.5">
            {record.risk_flags.map((flag, i) => (
              <li key={i}>{flag}</li>
            ))}
          </ul>
        ) : (
          <p className="text-slate-400">No elevated flags.</p>
        )}
      </Step>

      <Step title="2. Investigation Agent" active={investigated}>
        {investigated ? (
          <div className="space-y-2">
            <p>{record.investigation_narrative}</p>
            {record.investigation_patterns && record.investigation_patterns.length > 0 && (
              <ul className="list-inside list-disc space-y-0.5">
                {record.investigation_patterns.map((p, i) => (
                  <li key={i}>{p}</li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <p className="text-slate-400">Skipped — risk score below the investigation threshold.</p>
        )}
      </Step>

      <Step title="3. RAG Evidence Agent" active={record.evidence.length > 0}>
        {record.evidence.length > 0 ? (
          <p>{record.evidence.length} related case(s)/policy doc(s) retrieved — see Evidence panel.</p>
        ) : (
          <p className="text-slate-400">No evidence retrieved.</p>
        )}
      </Step>

      <Step title="4. Explanation Agent" active>
        <p className="mb-2 font-medium text-slate-800">{record.explanation_summary}</p>
        <ul className="list-inside list-disc space-y-0.5">
          {record.explanation.map((reason, i) => (
            <li key={i}>{reason}</li>
          ))}
        </ul>
      </Step>

      <Step title="5. Decision Agent" active>
        <div className="mb-1 flex items-center gap-2">
          <span>Recommended action:</span>
          <ActionBadge action={record.recommended_action} />
        </div>
        <p className="text-slate-500">{record.decision_rationale}</p>
      </Step>
    </div>
  );
}
