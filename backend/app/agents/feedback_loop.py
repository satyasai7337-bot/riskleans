"""Feedback loop -- deterministic, not an LLM call.

Human review decisions (approve/hold/reject) are the ground truth this system
never otherwise uses. After each review, recompute the merchant's dispute_rate
from confirmed outcomes and re-tier it (standard/elevated/high) using the same
thresholds `generate_merchants` seeds with. This is what turns the platform
from a static scorer into one that improves from its own review queue: a
merchant that racks up confirmed-fraud rejections gets a heavier risk_score
contribution (`app/agents/risk_agent.py`) on every future transaction,
without anyone retraining a model.
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.investigation_record import InvestigationRecord
from app.models.merchant import Merchant
from app.models.transaction import Transaction


def _tier_for(dispute_rate: float) -> str:
    settings = get_settings()
    if dispute_rate > settings.merchant_high_risk_dispute_rate:
        return "high"
    if dispute_rate > settings.merchant_elevated_dispute_rate:
        return "elevated"
    return "standard"


async def recompute_merchant_risk(session: AsyncSession, merchant_id: uuid.UUID) -> None:
    settings = get_settings()

    reviewed_stmt = (
        select(func.count())
        .select_from(InvestigationRecord)
        .join(Transaction, Transaction.id == InvestigationRecord.transaction_id)
        .where(Transaction.merchant_id == merchant_id, InvestigationRecord.human_decision.is_not(None))
    )
    reviewed_count = (await session.execute(reviewed_stmt)).scalar() or 0
    if reviewed_count < settings.merchant_min_reviews_for_recompute:
        return

    rejected_stmt = reviewed_stmt.where(InvestigationRecord.human_decision == "reject")
    rejected_count = (await session.execute(rejected_stmt)).scalar() or 0

    merchant = await session.get(Merchant, merchant_id)
    if merchant is None:
        return

    merchant.dispute_rate = round(rejected_count / reviewed_count, 3)
    merchant.risk_tier = _tier_for(merchant.dispute_rate)
