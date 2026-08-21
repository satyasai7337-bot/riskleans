import { notFound } from "next/navigation";
import { api } from "@/lib/api";
import { AgentTimeline } from "@/components/AgentTimeline";
import { EvidencePanel } from "@/components/EvidencePanel";
import { ReviewActions } from "@/components/ReviewActions";

export default async function TransactionDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;

  let transaction;
  try {
    transaction = await api.getTransaction(id);
  } catch {
    notFound();
  }

  const record = transaction!.investigation;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          {transaction!.currency} {transaction!.amount.toLocaleString()} — {transaction!.merchant_name}
        </h1>
        <p className="text-sm text-slate-500">
          Customer: {transaction!.customer_name} · Location: {transaction!.location} ·{" "}
          {new Date(transaction!.created_at).toLocaleString()}
        </p>
      </div>

      {!record ? (
        <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
          No investigation record for this transaction yet.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <h2 className="mb-4 text-lg font-semibold text-slate-900">Agent pipeline</h2>
            <AgentTimeline record={record} />
          </div>
          <div className="space-y-6">
            <div>
              <h2 className="mb-3 text-lg font-semibold text-slate-900">Evidence</h2>
              <EvidencePanel items={record.evidence} />
            </div>
            <div>
              <h2 className="mb-3 text-lg font-semibold text-slate-900">Review</h2>
              <ReviewActions transactionId={transaction!.id} record={record} />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
