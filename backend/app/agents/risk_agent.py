import json

from pydantic import BaseModel, Field

from app.agents.signals import RiskSignals, signals_to_dict
from app.llm.client import LLMClient

SYSTEM_PROMPT = (
    "You are the Risk Scoring Agent in a payment fraud investigation system. "
    "You are given deterministic, pre-computed transaction signals -- never invent "
    "new facts or numbers. Weigh the given signals into a single risk score from 0 "
    "(certainly legitimate) to 100 (certainly fraudulent), and list which signals "
    "you weighed most heavily as flags."
)


class RiskAgentOutput(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    flags: list[str]
    summary: str


def _mock_risk_score(signals: RiskSignals) -> RiskAgentOutput:
    score = 0.0
    flags: list[str] = []

    amount_component = max(0.0, (signals.amount_ratio - 1.0) * 10)
    score += min(40.0, amount_component)
    if signals.amount_ratio >= 3:
        flags.append(f"amount is {signals.amount_ratio:.1f}x the customer's normal average")

    if signals.is_new_device:
        score += 15.0
        flags.append("transaction from a new/unrecognized device")

    if signals.is_new_merchant_for_customer:
        score += 10.0
        flags.append("first transaction with this merchant")

    failed_component = min(20.0, signals.recent_failed_attempts * 7.0)
    score += failed_component
    if signals.recent_failed_attempts > 0:
        flags.append(f"{signals.recent_failed_attempts} failed attempt(s) in the last 10 minutes")

    if signals.velocity_last_hour >= 4:
        score += 10.0
        flags.append(f"{signals.velocity_last_hour} transactions by this customer in the last hour")

    dispute_component = signals.merchant_dispute_rate * 20.0
    score += dispute_component
    if signals.merchant_dispute_rate >= 0.1:
        flags.append(f"merchant has an elevated dispute rate ({signals.merchant_dispute_rate:.0%})")

    if signals.location_changed:
        score += 10.0
        flags.append("transaction location differs from the customer's last known location")

    score = max(0, min(100, round(score)))
    summary = (
        f"Composite score {score}/100 from amount deviation, device/merchant novelty, "
        f"recent failures, velocity, merchant dispute rate, and location change."
    )
    return RiskAgentOutput(risk_score=score, flags=flags, summary=summary)


async def run_risk_agent(llm: LLMClient, signals: RiskSignals) -> RiskAgentOutput:
    user_prompt = (
        "Transaction signals (pre-computed, do not recompute):\n"
        f"{json.dumps(signals_to_dict(signals), indent=2)}\n\n"
        "Return a risk_score (0-100), a list of the most important flags in plain "
        "English, and a one-sentence summary of how you weighed the signals."
    )

    def mock_fn() -> dict:
        return _mock_risk_score(signals).model_dump()

    raw = await llm.generate_json(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=RiskAgentOutput,
        mock_fn=mock_fn,
    )
    return RiskAgentOutput.model_validate(raw)
