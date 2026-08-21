"""Deterministic feature extraction.

These numbers are computed in plain Python, not by an LLM -- the Risk Agent
weighs and explains them, it never invents them. Keeps the score defensible
and auditable, and lets tests cover the math without any LLM involved.
"""

from dataclasses import asdict, dataclass
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.merchant import Merchant
from app.models.transaction import Transaction


@dataclass
class RiskSignals:
    amount: float
    customer_avg_amount: float
    amount_ratio: float  # amount / customer's historical average (1.0 = typical)
    is_new_device: bool
    is_new_merchant_for_customer: bool
    recent_failed_attempts: int  # failed transactions by this customer in the last 10 minutes
    velocity_last_hour: int  # transaction count by this customer in the last hour
    merchant_dispute_rate: float  # 0.0 - 1.0
    merchant_risk_tier: str
    location_changed: bool


async def extract_signals(session: AsyncSession, transaction: Transaction) -> RiskSignals:
    merchant = await session.get(Merchant, transaction.merchant_id)

    customer_avg_stmt = select(func.avg(Transaction.amount)).where(
        Transaction.customer_id == transaction.customer_id,
        Transaction.id != transaction.id,
    )
    customer_avg_amount = (await session.execute(customer_avg_stmt)).scalar() or float(transaction.amount)
    amount_ratio = float(transaction.amount) / float(customer_avg_amount) if customer_avg_amount else 1.0

    is_new_device = False
    if transaction.device_id is not None:
        device = await session.get(Device, transaction.device_id)
        is_new_device = device is not None and device.first_seen_at >= transaction.created_at - timedelta(minutes=1)

    prior_merchant_stmt = select(func.count()).where(
        Transaction.customer_id == transaction.customer_id,
        Transaction.merchant_id == transaction.merchant_id,
        Transaction.id != transaction.id,
    )
    prior_merchant_count = (await session.execute(prior_merchant_stmt)).scalar() or 0
    is_new_merchant_for_customer = prior_merchant_count == 0

    ten_min_ago = transaction.created_at - timedelta(minutes=10)
    failed_stmt = select(func.count()).where(
        Transaction.customer_id == transaction.customer_id,
        Transaction.status == "failed",
        Transaction.created_at >= ten_min_ago,
        Transaction.created_at <= transaction.created_at,
    )
    recent_failed_attempts = (await session.execute(failed_stmt)).scalar() or 0

    one_hour_ago = transaction.created_at - timedelta(hours=1)
    velocity_stmt = select(func.count()).where(
        Transaction.customer_id == transaction.customer_id,
        Transaction.created_at >= one_hour_ago,
        Transaction.created_at <= transaction.created_at,
    )
    velocity_last_hour = (await session.execute(velocity_stmt)).scalar() or 0

    last_location_stmt = (
        select(Transaction.location)
        .where(
            Transaction.customer_id == transaction.customer_id,
            Transaction.id != transaction.id,
            Transaction.created_at < transaction.created_at,
        )
        .order_by(Transaction.created_at.desc())
        .limit(1)
    )
    last_location = (await session.execute(last_location_stmt)).scalar()
    location_changed = last_location is not None and last_location != transaction.location

    return RiskSignals(
        amount=float(transaction.amount),
        customer_avg_amount=float(customer_avg_amount),
        amount_ratio=round(amount_ratio, 2),
        is_new_device=is_new_device,
        is_new_merchant_for_customer=is_new_merchant_for_customer,
        recent_failed_attempts=int(recent_failed_attempts),
        velocity_last_hour=int(velocity_last_hour),
        merchant_dispute_rate=float(merchant.dispute_rate) if merchant else 0.0,
        merchant_risk_tier=merchant.risk_tier if merchant else "standard",
        location_changed=location_changed,
    )


def signals_to_dict(signals: RiskSignals) -> dict:
    return asdict(signals)
