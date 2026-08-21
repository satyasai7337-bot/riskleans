import { api } from "@/lib/api";
import { TransactionTable } from "@/components/TransactionTable";
import { SimulateButton } from "@/components/SimulateButton";

function StatTile({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </div>
  );
}

export default async function DashboardPage() {
  let stats;
  let transactions;
  let loadError: string | null = null;

  try {
    [stats, transactions] = await Promise.all([api.getDashboardStats(), api.listTransactions()]);
  } catch (err) {
    loadError = err instanceof Error ? err.message : "Failed to reach the backend API.";
  }

  if (loadError) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        <p className="font-medium">Could not load the dashboard.</p>
        <p className="mt-1">{loadError}</p>
        <p className="mt-2 text-red-500">
          Is the backend running (uvicorn on :8000) and seeded (`python -m app.data.seed`)?
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Risk Dashboard</h1>
          <p className="text-sm text-slate-500">Live view of transactions run through the agentic risk pipeline.</p>
        </div>
        <SimulateButton />
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <StatTile label="Total investigated" value={stats!.total_investigated} />
        <StatTile label="Pending review" value={stats!.pending_review_count} />
        <StatTile label="Approved" value={stats!.approved_count} />
        <StatTile label="Verify recommended" value={stats!.verify_recommended_count} />
        <StatTile label="Held" value={stats!.held_count} />
        <StatTile label="Avg risk score" value={stats!.avg_risk_score} />
      </div>

      <div>
        <h2 className="mb-3 text-lg font-semibold text-slate-900">Recent transactions</h2>
        <TransactionTable transactions={transactions!} />
      </div>
    </div>
  );
}
