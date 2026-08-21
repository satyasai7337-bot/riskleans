import { api } from "@/lib/api";
import { TransactionTable } from "@/components/TransactionTable";

export default async function ReviewQueuePage() {
  const transactions = await api.listTransactions({ status: "pending_review" });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Review Queue</h1>
        <p className="text-sm text-slate-500">
          Transactions the Decision Agent recommended to verify or hold -- the AI recommends, a human decides.
        </p>
      </div>
      <TransactionTable transactions={transactions} />
    </div>
  );
}
