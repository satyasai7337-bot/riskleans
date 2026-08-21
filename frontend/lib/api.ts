import type { DashboardStats, InvestigationRecord, TransactionListItem, TransactionOut } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`API ${res.status} on ${path}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listTransactions: (params?: { status?: string; min_risk?: number }) => {
    const query = new URLSearchParams();
    if (params?.status) query.set("status", params.status);
    if (params?.min_risk !== undefined) query.set("min_risk", String(params.min_risk));
    const qs = query.toString();
    return request<TransactionListItem[]>(`/api/transactions${qs ? `?${qs}` : ""}`);
  },

  getTransaction: (id: string) => request<TransactionOut>(`/api/transactions/${id}`),

  simulateTransaction: (profile: "normal" | "suspicious") =>
    request<TransactionOut>(`/api/transactions/simulate?profile=${profile}`, { method: "POST" }),

  reviewTransaction: (
    id: string,
    body: { decision: "approve" | "hold" | "reject"; reviewer: string; notes?: string },
    reviewerToken?: string,
  ) =>
    request<InvestigationRecord>(`/api/transactions/${id}/review`, {
      method: "POST",
      body: JSON.stringify(body),
      headers: reviewerToken ? { Authorization: `Bearer ${reviewerToken}` } : undefined,
    }),

  getDashboardStats: () => request<DashboardStats>("/api/dashboard/stats"),
};
