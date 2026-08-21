import time

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.decision_agent import run_decision_agent
from app.agents.evidence_agent import EvidenceOutput, evidence_to_dicts, run_evidence_agent
from app.agents.explanation_agent import run_explanation_agent
from app.agents.investigation_agent import run_investigation_agent
from app.agents.risk_agent import run_risk_agent
from app.agents.signals import extract_signals, signals_to_dict
from app.core.config import get_settings
from app.llm.client import LLMClient
from app.llm.embeddings import EmbeddingClient
from app.models.investigation_record import InvestigationRecord
from app.models.transaction import Transaction


async def run_pipeline(
    session: AsyncSession,
    llm: LLMClient,
    embed_client: EmbeddingClient,
    transaction: Transaction,
) -> InvestigationRecord:
    settings = get_settings()
    timings: dict[str, float] = {}

    def _ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 1)

    start = time.perf_counter()
    signals = await extract_signals(session, transaction)
    timings["signal_extraction"] = _ms(start)

    start = time.perf_counter()
    risk_output = await run_risk_agent(llm, signals)
    timings["risk_agent"] = _ms(start)

    investigation_output = None
    evidence_output = EvidenceOutput(items=[])
    if risk_output.risk_score >= settings.investigation_threshold:
        start = time.perf_counter()
        investigation_output = await run_investigation_agent(llm, session, transaction, signals)
        timings["investigation_agent"] = _ms(start)

        start = time.perf_counter()
        evidence_output = await run_evidence_agent(embed_client, session, signals, investigation_output)
        timings["evidence_agent"] = _ms(start)

    start = time.perf_counter()
    explanation_output = await run_explanation_agent(
        llm, signals, risk_output, investigation_output, evidence_output
    )
    timings["explanation_agent"] = _ms(start)

    start = time.perf_counter()
    decision_output = run_decision_agent(risk_output.risk_score, explanation_output.summary)
    timings["decision_agent"] = _ms(start)

    timings["total"] = round(sum(timings.values()), 1)

    status = "pending_review" if decision_output.requires_human_review else "approved"

    record = InvestigationRecord(
        transaction_id=transaction.id,
        risk_score=risk_output.risk_score,
        signals=signals_to_dict(signals),
        risk_flags=risk_output.flags,
        investigation_narrative=investigation_output.narrative if investigation_output else None,
        investigation_patterns=investigation_output.patterns if investigation_output else None,
        evidence=evidence_to_dicts(evidence_output),
        explanation=explanation_output.reasons,
        explanation_summary=explanation_output.summary,
        recommended_action=decision_output.action,
        decision_rationale=decision_output.rationale,
        status=status,
        agent_timings=timings,
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return record
