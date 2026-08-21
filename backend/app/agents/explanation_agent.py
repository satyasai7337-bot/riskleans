import json

from pydantic import BaseModel

from app.agents.evidence_agent import EvidenceOutput
from app.agents.investigation_agent import InvestigationOutput
from app.agents.risk_agent import RiskAgentOutput
from app.agents.signals import RiskSignals, signals_to_dict
from app.llm.client import LLMClient

SYSTEM_PROMPT = (
    "You are the Explanation Agent in a payment fraud investigation system. Turn a "
    "risk score, signals, investigation findings, and retrieved evidence into a short "
    "list of plain-English reasons a human reviewer can act on. Never just say "
    "'transaction rejected' -- always give specific, quantified reasons. Do not "
    "recommend an action; that is a separate agent's job."
)


class ExplanationOutput(BaseModel):
    reasons: list[str]
    summary: str


def _mock_explanation(
    signals: RiskSignals,
    risk: RiskAgentOutput,
    investigation: InvestigationOutput | None,
    evidence: EvidenceOutput,
) -> ExplanationOutput:
    reasons: list[str] = []

    if signals.amount_ratio >= 1.5:
        reasons.append(f"Transaction amount is {signals.amount_ratio:.1f}x the customer's normal average.")
    if signals.is_new_device:
        reasons.append("New, previously unseen device used for this transaction.")
    if signals.is_new_merchant_for_customer:
        reasons.append("First-ever transaction between this customer and this merchant.")
    if signals.recent_failed_attempts > 0:
        reasons.append(f"{signals.recent_failed_attempts} failed transaction(s) in the previous 10 minutes.")
    if signals.velocity_last_hour >= 4:
        reasons.append(f"{signals.velocity_last_hour} transactions from this customer within the last hour.")
    if signals.merchant_dispute_rate >= 0.1:
        reasons.append(f"Merchant has an elevated recent dispute rate of {signals.merchant_dispute_rate:.0%}.")
    if signals.location_changed:
        reasons.append("Transaction location differs from the customer's last known location.")
    if investigation and investigation.prior_incidents_count > 0:
        reasons.append(f"{investigation.prior_incidents_count} prior transaction(s) from this customer were held or rejected for risk.")
    if evidence.items:
        top = evidence.items[0]
        reasons.append(f"Similar to a previously catalogued case: \"{top.title}\" ({top.similarity:.0%} similarity).")

    if not reasons:
        reasons.append("No individually elevated signals; risk score reflects a low combined baseline.")

    summary = f"Risk score {risk.risk_score}/100 driven primarily by: {risk.summary}"
    return ExplanationOutput(reasons=reasons, summary=summary)


async def run_explanation_agent(
    llm: LLMClient,
    signals: RiskSignals,
    risk: RiskAgentOutput,
    investigation: InvestigationOutput | None,
    evidence: EvidenceOutput,
) -> ExplanationOutput:
    user_prompt = (
        f"Risk score: {risk.risk_score}\nRisk flags: {risk.flags}\n\n"
        f"Signals:\n{json.dumps(signals_to_dict(signals), indent=2)}\n\n"
        f"Investigation narrative: {investigation.narrative if investigation else 'N/A (below investigation threshold)'}\n"
        f"Investigation patterns: {investigation.patterns if investigation else []}\n\n"
        f"Evidence:\n{json.dumps([e.model_dump() for e in evidence.items], indent=2)}\n\n"
        "Produce a list of specific, quantified reasons and a one-sentence summary."
    )

    def mock_fn() -> dict:
        return _mock_explanation(signals, risk, investigation, evidence).model_dump()

    raw = await llm.generate_json(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ExplanationOutput,
        mock_fn=mock_fn,
    )
    return ExplanationOutput.model_validate(raw)
