import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.feedback_loop import recompute_merchant_risk
from app.core.config import get_settings
from app.core.db import get_session
from app.models.investigation_record import InvestigationRecord
from app.models.transaction import Transaction
from app.schemas.review import ReviewRequest
from app.schemas.transaction import InvestigationRecordOut

router = APIRouter(prefix="/api/transactions", tags=["review"])

_DECISION_TO_STATUS = {
    "approve": "approved",
    "hold": "held",
    "reject": "rejected",
}


async def require_reviewer_token(authorization: str | None = Header(None)) -> None:
    """Gate on a shared bearer token; a real deployment would use per-reviewer
    JWT/SSO here instead, and set `human_reviewer` from the verified identity."""
    settings = get_settings()
    if not settings.review_api_token:
        return  # no token configured -- auth disabled for local/dev use
    if authorization != f"Bearer {settings.review_api_token}":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid reviewer credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post(
    "/{transaction_id}/review",
    response_model=InvestigationRecordOut,
    dependencies=[Depends(require_reviewer_token)],
)
async def review_transaction(
    transaction_id: uuid.UUID,
    payload: ReviewRequest,
    session: AsyncSession = Depends(get_session),
) -> InvestigationRecordOut:
    stmt = select(InvestigationRecord).where(InvestigationRecord.transaction_id == transaction_id)
    record = (await session.execute(stmt)).scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="No investigation record for this transaction")

    record.human_decision = payload.decision
    record.human_reviewer = payload.reviewer
    record.human_notes = payload.notes
    record.status = _DECISION_TO_STATUS[payload.decision]
    record.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)

    transaction = await session.get(Transaction, record.transaction_id)
    if transaction is not None:
        await recompute_merchant_risk(session, transaction.merchant_id)

    await session.commit()
    await session.refresh(record)
    return InvestigationRecordOut.model_validate(record)
