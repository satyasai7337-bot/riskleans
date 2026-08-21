import Link from "next/link";
import type { TransactionListItem } from "@/lib/types";
import { ActionBadge, RiskBadge } from "./RiskBadge";

export function TransactionTable({ transactions }: { transactions: TransactionListItem[] }) {
  if (transactions.length === 0) {
    return <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">No transactions yet.</p>;
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
          <tr>
            <th className="px-4 py-3">Customer</th>
            <th className="px-4 py-3">Merchant</th>
            <th className="px-4 py-3">Amount</th>
            <th className="px-4 py-3">Location</th>
            <th className="px-4 py-3">Risk score</th>
            <th className="px-4 py-3">Recommended</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">When</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {transactions.map((t) => (
            <tr key={t.id} className="hover:bg-slate-50">
              <td className="px-4 py-3">
                <Link href={`/transactions/${t.id}`} className="font-medium text-slate-900 hover:underline">
                  {t.customer_name}
                </Link>
              </td>
              <td className="px-4 py-3 text-slate-600">{t.merchant_name}</td>
              <td className="px-4 py-3 text-slate-900">
                {t.currency} {t.amount.toLocaleString()}
              </td>
              <td className="px-4 py-3 text-slate-600">{t.location}</td>
              <td className="px-4 py-3">
                <RiskBadge score={t.risk_score} />
              </td>
              <td className="px-4 py-3">
                <ActionBadge action={t.recommended_action} />
              </td>
              <td className="px-4 py-3 text-slate-600">{t.status ?? "—"}</td>
              <td className="px-4 py-3 text-slate-400">{new Date(t.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
