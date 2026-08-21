import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class InvestigationRecord(Base):
    """Full trace of one run of the agent pipeline for a transaction."""

    __tablename__ = "investigation_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("transactions.id"), unique=True)

    risk_score: Mapped[int] = mapped_column(Integer)
    signals: Mapped[dict] = mapped_column(JSONB)  # deterministic feature snapshot
    risk_flags: Mapped[list] = mapped_column(JSONB)  # flags from the Risk Agent

    investigation_narrative: Mapped[str | None] = mapped_column(Text, nullable=True)
    investigation_patterns: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    evidence: Mapped[list] = mapped_column(JSONB, default=list)  # RAG citations
    explanation: Mapped[list] = mapped_column(JSONB, default=list)  # human-readable reason bullets
    explanation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Per-agent wall-clock time in ms, keyed by step name. Lets us show where a
    # transaction's latency actually goes -- e.g. deterministic signal extraction
    # is ~5ms while an LLM call is 500-1500ms -- without any external tracing tool.
    agent_timings: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    recommended_action: Mapped[str] = mapped_column(String(20))  # approve | verify | hold
    decision_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    # status lifecycle: pending_review -> approved | verified | held | rejected
    status: Mapped[str] = mapped_column(String(20), default="pending_review")
    human_decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    human_reviewer: Mapped[str | None] = mapped_column(String(120), nullable=True)
    human_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    reviewed_at: Mapped[datetime | None] = mapped_column(nullable=True)
