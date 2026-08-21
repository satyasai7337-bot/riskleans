import json

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.signals import RiskSignals, signals_to_dict
from app.llm.client import LLMClient
from app.models.investigation_record import InvestigationRecord
from app.models.transaction import Transaction

SYSTEM_PROMPT = (
    "You are the Investigation Agent in a payment fraud investigation system. "
    "A transaction has been flagged as elevated risk. You are given the customer's "
    "recent transaction history and prior investigation outcomes. Explain, in plain "
    "language, what happened with this customer previously and whether the current "
    "transaction fits a recognizable pattern (e.g. escalating amounts, repeated new "
    "devices, prior holds). Do not restate 'fraud detected' -- describe the history."
)


class InvestigationOutput(BaseModel):
    narrative: str
    patterns: list[str]
    prior_incidents_count: int


async def _gather_history(session: AsyncSession, transaction: Transaction) -> dict:
    recent_txns_stmt = (
        select(Transaction)
        .where(Transaction.customer_id == transaction.customer_id, Transaction.id != transaction.id)
        .order_by(Transaction.created_at.desc())
        .limit(10)
    )
    recent_txns = (await session.execute(recent_txns_stmt)).scalars().all()

    prior_investigations_stmt = (
        select(InvestigationRecord)
        .join(Transaction, Transaction.id == InvestigationRecord.transaction_id)
        .where(Transaction.customer_id == transaction.customer_id)
        .order_by(InvestigationRecord.created_at.desc())
        .limit(10)
    )
    prior_investigations = (await session.execute(prior_investigations_stmt)).scalars().all()
    prior_incidents = [
        rec for rec in prior_investigations if rec.status in ("held", "rejected") or rec.recommended_action == "hold"
    ]

    return {
        "recent_transaction_count": len(recent_txns),
        "recent_transactions": [
            {
                "amount": float(t.amount),
                "merchant_id": str(t.merchant_id),
                "status": t.status,
                "created_at": t.created_at.isoformat(),
            }
            for t in recent_txns
        ],
        "prior_investigation_count": len(prior_investigations),
        "prior_high_risk_incidents": len(prior_incidents),
    }


def _mock_investigation(history: dict, signals: RiskSignals) -> InvestigationOutput:
    patterns: list[str] = []
    txn_count = history["recent_transaction_count"]
    incidents = history["prior_high_risk_incidents"]

    if incidents > 0:
        patterns.append(f"{incidents} prior transaction(s) from this customer were held or rejected")
    if signals.velocity_last_hour >= 4:
        patterns.append("rapid succession of transactions suggests possible account takeover or card testing")
    if signals.is_new_device and signals.is_new_merchant_for_customer:
        patterns.append("combination of new device and new merchant is atypical for this customer")
    if not patterns:
        patterns.append("no strong recurring pattern found, but current signals are individually elevated")

    if txn_count == 0:
        narrative = (
            "This customer has no prior transaction history in our records, so this transaction cannot be "
            "compared against an established baseline -- elevated risk from novelty alone."
        )
    else:
        narrative = (
            f"Reviewed the customer's last {txn_count} transaction(s) and {history['prior_investigation_count']} "
            f"prior investigation record(s). {incidents} of those were previously held or rejected for risk. "
            + " ".join(patterns)
        )

    return InvestigationOutput(
        narrative=narrative,
        patterns=patterns,
        prior_incidents_count=incidents,
    )


async def run_investigation_agent(
    llm: LLMClient, session: AsyncSession, transaction: Transaction, signals: RiskSignals
) -> InvestigationOutput:
    history = await _gather_history(session, transaction)

    user_prompt = (
        "Current transaction signals:\n"
        f"{json.dumps(signals_to_dict(signals), indent=2)}\n\n"
        "Customer history:\n"
        f"{json.dumps(history, indent=2)}\n\n"
        "Write a short narrative (2-4 sentences) describing what happened with this "
        "customer previously and list any recognizable patterns."
    )

    def mock_fn() -> dict:
        return _mock_investigation(history, signals).model_dump()

    raw = await llm.generate_json(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=InvestigationOutput,
        mock_fn=mock_fn,
    )
    return InvestigationOutput.model_validate(raw)
