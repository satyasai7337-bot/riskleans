from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_session
from app.models.customer import Customer
from app.models.investigation_record import InvestigationRecord
from app.models.merchant import Merchant
from app.models.transaction import Transaction
from app.schemas.dashboard import DashboardStats
from app.schemas.transaction import TransactionListItem

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


async def _count(session: AsyncSession, **filters: str) -> int:
    stmt = select(func.count()).select_from(InvestigationRecord)
    for column, value in filters.items():
        stmt = stmt.where(getattr(InvestigationRecord, column) == value)
    return (await session.execute(stmt)).scalar() or 0


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(session: AsyncSession = Depends(get_session)) -> DashboardStats:
    settings = get_settings()

    total = (await session.execute(select(func.count()).select_from(InvestigationRecord))).scalar() or 0
    pending = await _count(session, status="pending_review")
    avg_score = (await session.execute(select(func.avg(InvestigationRecord.risk_score)))).scalar() or 0.0

    high_risk_stmt = (
        select(Transaction, InvestigationRecord, Customer, Merchant)
        .join(InvestigationRecord, InvestigationRecord.transaction_id == Transaction.id)
        .join(Customer, Customer.id == Transaction.customer_id)
        .join(Merchant, Merchant.id == Transaction.merchant_id)
        .where(InvestigationRecord.risk_score >= settings.verify_threshold)
        .order_by(InvestigationRecord.created_at.desc())
        .limit(10)
    )
    rows = (await session.execute(high_risk_stmt)).all()
    recent_high_risk = [
        TransactionListItem(
            id=txn.id,
            customer_name=customer.name,
            merchant_name=merchant.name,
            amount=float(txn.amount),
            currency=txn.currency,
            location=txn.location,
            created_at=txn.created_at,
            risk_score=record.risk_score,
            recommended_action=record.recommended_action,
            status=record.status,
        )
        for txn, record, customer, merchant in rows
    ]

    return DashboardStats(
        total_investigated=total,
        pending_review_count=pending,
        approved_count=await _count(session, status="approved"),
        verify_recommended_count=await _count(session, recommended_action="verify"),
        held_count=await _count(session, status="held"),
        rejected_count=await _count(session, status="rejected"),
        avg_risk_score=round(float(avg_score), 1),
        recent_high_risk=recent_high_risk,
    )
