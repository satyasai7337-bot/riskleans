"""RAG Evidence Agent -- retrieval only, no generation.

Embeds a description of the current transaction and does pgvector cosine
similarity search over the historical fraud-case and risk-policy corpora,
returning cited evidence rather than fabricated context.
"""

import json

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.investigation_agent import InvestigationOutput
from app.agents.signals import RiskSignals, signals_to_dict
from app.llm.embeddings import EmbeddingClient
from app.models.fraud_case import FraudCase
from app.models.risk_policy import RiskPolicyDoc

TOP_K = 3


class EvidenceItem(BaseModel):
    source_type: str  # "fraud_case" | "risk_policy"
    title: str
    snippet: str
    similarity: float


class EvidenceOutput(BaseModel):
    items: list[EvidenceItem]


def _build_query_text(signals: RiskSignals, investigation: InvestigationOutput | None) -> str:
    parts = [
        f"Transaction amount ratio {signals.amount_ratio}x customer average.",
        f"New device: {signals.is_new_device}. New merchant: {signals.is_new_merchant_for_customer}.",
        f"Recent failed attempts: {signals.recent_failed_attempts}. Velocity last hour: {signals.velocity_last_hour}.",
        f"Merchant dispute rate: {signals.merchant_dispute_rate}. Location changed: {signals.location_changed}.",
    ]
    if investigation:
        parts.append(investigation.narrative)
        parts.extend(investigation.patterns)
    return " ".join(parts)


async def run_evidence_agent(
    embed_client: EmbeddingClient,
    session: AsyncSession,
    signals: RiskSignals,
    investigation: InvestigationOutput | None,
) -> EvidenceOutput:
    query_text = _build_query_text(signals, investigation)
    query_embedding = await embed_client.embed(query_text)

    fraud_stmt = (
        select(FraudCase, FraudCase.embedding.cosine_distance(query_embedding).label("distance"))
        .order_by("distance")
        .limit(TOP_K)
    )
    fraud_rows = (await session.execute(fraud_stmt)).all()

    policy_stmt = (
        select(RiskPolicyDoc, RiskPolicyDoc.embedding.cosine_distance(query_embedding).label("distance"))
        .order_by("distance")
        .limit(TOP_K)
    )
    policy_rows = (await session.execute(policy_stmt)).all()

    items: list[EvidenceItem] = []
    for case, distance in fraud_rows:
        items.append(
            EvidenceItem(
                source_type="fraud_case",
                title=case.title,
                snippet=case.description[:280],
                similarity=round(1 - float(distance), 4),
            )
        )
    for doc, distance in policy_rows:
        items.append(
            EvidenceItem(
                source_type="risk_policy",
                title=doc.title,
                snippet=doc.content[:280],
                similarity=round(1 - float(distance), 4),
            )
        )

    items.sort(key=lambda item: item.similarity, reverse=True)
    return EvidenceOutput(items=items)


def evidence_to_dicts(evidence: EvidenceOutput) -> list[dict]:
    return json.loads(evidence.model_dump_json())["items"]
