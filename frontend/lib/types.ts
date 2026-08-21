export type EvidenceItem = {
  source_type: "fraud_case" | "risk_policy";
  title: string;
  snippet: string;
  similarity: number;
};

export type RecommendedAction = "approve" | "verify" | "hold";

export type InvestigationRecord = {
  id: string;
  transaction_id: string;
  risk_score: number;
  signals: Record<string, unknown>;
  risk_flags: string[];
  investigation_narrative: string | null;
  investigation_patterns: string[] | null;
  evidence: EvidenceItem[];
  explanation: string[];
  explanation_summary: string | null;
  recommended_action: RecommendedAction;
  decision_rationale: string | null;
  status: string;
  human_decision: string | null;
  human_reviewer: string | null;
  human_notes: string | null;
  created_at: string;
  reviewed_at: string | null;
};

export type TransactionListItem = {
  id: string;
  customer_name: string;
  merchant_name: string;
  amount: number;
  currency: string;
  location: string;
  created_at: string;
  risk_score: number | null;
  recommended_action: RecommendedAction | null;
  status: string | null;
};

export type TransactionOut = {
  id: string;
  customer_id: string;
  customer_name: string;
  merchant_id: string;
  merchant_name: string;
  device_id: string | null;
  amount: number;
  currency: string;
  location: string;
  status: string;
  created_at: string;
  investigation: InvestigationRecord | null;
};

export type DashboardStats = {
  total_investigated: number;
  pending_review_count: number;
  approved_count: number;
  verify_recommended_count: number;
  held_count: number;
  rejected_count: number;
  avg_risk_score: number;
  recent_high_risk: TransactionListItem[];
};
