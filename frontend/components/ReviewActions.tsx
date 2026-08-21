"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { InvestigationRecord } from "@/lib/types";

export function ReviewActions({ transactionId, record }: { transactionId: string; record: InvestigationRecord }) {
  const router = useRouter();
  const [reviewer, setReviewer] = useState("");
  const [notes, setNotes] = useState("");
  const [reviewerToken, setReviewerToken] = useState("");
  const [submitting, setSubmitting] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const alreadyReviewed = record.human_decision !== null;

  async function submit(decision: "approve" | "hold" | "reject") {
    if (!reviewer.trim()) {
      setError("Enter your name before recording a decision.");
      return;
    }
    setError(null);
    setSubmitting(decision);
    try {
      await api.reviewTransaction(
        transactionId,
        { decision, reviewer, notes: notes || undefined },
        reviewerToken || undefined,
      );
      router.refresh();
    } catch (err) {
      setError(
        err instanceof Error && err.message.includes("401")
          ? "Invalid or missing reviewer access token."
          : err instanceof Error
            ? err.message
            : "Failed to record decision.",
      );
    } finally {
      setSubmitting(null);
    }
  }

  if (alreadyReviewed) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm">
        <p className="font-medium text-slate-900">
          Reviewed by {record.human_reviewer}: <span className="uppercase">{record.human_decision}</span>
        </p>
        {record.human_notes && <p className="mt-1 text-slate-600">{record.human_notes}</p>}
        {record.reviewed_at && (
          <p className="mt-1 text-xs text-slate-400">{new Date(record.reviewed_at).toLocaleString()}</p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-3 rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-sm font-medium text-slate-900">Human-in-the-loop decision</p>
      <input
        type="text"
        placeholder="Your name"
        value={reviewer}
        onChange={(e) => setReviewer(e.target.value)}
        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
      />
      <textarea
        placeholder="Notes (optional)"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
        rows={2}
      />
      <input
        type="password"
        placeholder="Reviewer access token"
        value={reviewerToken}
        onChange={(e) => setReviewerToken(e.target.value)}
        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
      />
      {error && <p className="text-sm text-red-600">{error}</p>}
      <div className="flex gap-2">
        <button
          onClick={() => submit("approve")}
          disabled={submitting !== null}
          className="rounded bg-green-600 px-3 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
        >
          {submitting === "approve" ? "Approving…" : "Approve"}
        </button>
        <button
          onClick={() => submit("hold")}
          disabled={submitting !== null}
          className="rounded bg-amber-600 px-3 py-2 text-sm font-medium text-white hover:bg-amber-700 disabled:opacity-50"
        >
          {submitting === "hold" ? "Holding…" : "Keep on hold"}
        </button>
        <button
          onClick={() => submit("reject")}
          disabled={submitting !== null}
          className="rounded bg-red-600 px-3 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
        >
          {submitting === "reject" ? "Rejecting…" : "Reject"}
        </button>
      </div>
    </div>
  );
}
