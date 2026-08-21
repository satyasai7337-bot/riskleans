"""Decision Agent -- deliberately NOT an LLM call.

Action thresholds are hardcoded here, not left to a model to decide, because
mapping a risk score to an action is a safety-critical financial decision.
The Explanation Agent's output feeds the human-readable rationale, but the
threshold logic below is the sole source of truth for what action gets
recommended. High-risk transactions always come back as `requires_human_review`
-- the system recommends, it never auto-executes a hold or rejection.
"""

from pydantic import BaseModel

from app.core.config import get_settings

ACTION_APPROVE = "approve"
ACTION_VERIFY = "verify"
ACTION_HOLD = "hold"


class DecisionOutput(BaseModel):
    action: str
    requires_human_review: bool
    rationale: str


def run_decision_agent(risk_score: int, explanation_summary: str) -> DecisionOutput:
    settings = get_settings()

    if risk_score >= settings.hold_threshold:
        action = ACTION_HOLD
        requires_human_review = True
        rationale = f"Risk score {risk_score} >= hold threshold ({settings.hold_threshold}). {explanation_summary}"
    elif risk_score >= settings.verify_threshold:
        action = ACTION_VERIFY
        requires_human_review = True
        rationale = (
            f"Risk score {risk_score} is between verify ({settings.verify_threshold}) and hold "
            f"({settings.hold_threshold}) thresholds -- step-up verification recommended. {explanation_summary}"
        )
    else:
        action = ACTION_APPROVE
        requires_human_review = False
        rationale = f"Risk score {risk_score} is below the verify threshold ({settings.verify_threshold}). {explanation_summary}"

    return DecisionOutput(action=action, requires_human_review=requires_human_review, rationale=rationale)
