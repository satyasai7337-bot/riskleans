"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function SimulateButton() {
  const router = useRouter();
  const [loading, setLoading] = useState<"normal" | "suspicious" | null>(null);

  async function simulate(profile: "normal" | "suspicious") {
    setLoading(profile);
    try {
      const txn = await api.simulateTransaction(profile);
      router.push(`/transactions/${txn.id}`);
    } finally {
      setLoading(null);
    }
  }

  return (
    <div className="flex gap-2">
      <button
        onClick={() => simulate("normal")}
        disabled={loading !== null}
        className="rounded border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
      >
        {loading === "normal" ? "Simulating…" : "Simulate normal transaction"}
      </button>
      <button
        onClick={() => simulate("suspicious")}
        disabled={loading !== null}
        className="rounded bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
      >
        {loading === "suspicious" ? "Simulating…" : "Simulate suspicious transaction"}
      </button>
    </div>
  );
}
