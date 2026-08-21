import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TransactionCreate(BaseModel):
    customer_id: uuid.UUID
    merchant_id: uuid.UUID
    device_id: uuid.UUID | None = None
    amount: float
    currency: str = "INR"
    location: str
    status: str = "processed"


class EvidenceItemOut(BaseModel):
    source_type: str
    title: str
    snippet: str
    similarity: float


class InvestigationRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_id: uuid.UUID
    risk_score: int
    signals: dict
    risk_flags: list
    investigation_narrative: str | None
    investigation_patterns: list | None
    evidence: list
    explanation: list
    explanation_summary: str | None
    recommended_action: str
    decision_rationale: str | None
    status: str
    human_decision: str | None
    human_reviewer: str | None
    human_notes: str | None
    agent_timings: dict | None = None
    created_at: datetime
    reviewed_at: datetime | None


class TransactionListItem(BaseModel):
    id: uuid.UUID
    customer_name: str
    merchant_name: str
    amount: float
    currency: str
    location: str
    created_at: datetime
    risk_score: int | None = None
    recommended_action: str | None = None
    status: str | None = None


class TransactionOut(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    customer_name: str
    merchant_id: uuid.UUID
    merchant_name: str
    device_id: uuid.UUID | None
    amount: float
    currency: str
    location: str
    status: str
    created_at: datetime
    investigation: InvestigationRecordOut | None = None
