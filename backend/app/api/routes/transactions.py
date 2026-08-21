import random
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import run_pipeline
from app.core.db import get_session
from app.llm.client import LLMClient, get_llm_client
from app.llm.embeddings import EmbeddingClient, get_embedding_client
from app.models.customer import Customer
from app.models.device import Device
from app.models.investigation_record import InvestigationRecord
from app.models.merchant import Merchant
from app.models.transaction import Transaction
from app.schemas.transaction import InvestigationRecordOut, TransactionCreate, TransactionListItem, TransactionOut

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


async def _to_transaction_out(session: AsyncSession, transaction: Transaction) -> TransactionOut:
    customer = await session.get(Customer, transaction.customer_id)
    merchant = await session.get(Merchant, transaction.merchant_id)
    investigation_stmt = select(InvestigationRecord).where(InvestigationRecord.transaction_id == transaction.id)
    investigation = (await session.execute(investigation_stmt)).scalar_one_or_none()

    return TransactionOut(
        id=transaction.id,
        customer_id=transaction.customer_id,
        customer_name=customer.name if customer else "Unknown",
        merchant_id=transaction.merchant_id,
        merchant_name=merchant.name if merchant else "Unknown",
        device_id=transaction.device_id,
        amount=float(transaction.amount),
        currency=transaction.currency,
        location=transaction.location,
        status=transaction.status,
        created_at=transaction.created_at,
        investigation=InvestigationRecordOut.model_validate(investigation) if investigation else None,
    )


async def _find_by_idempotency_key(session: AsyncSession, key: str) -> Transaction | None:
    stmt = select(Transaction).where(Transaction.idempotency_key == key)
    return (await session.execute(stmt)).scalar_one_or_none()


@router.post("", response_model=TransactionOut)
async def create_transaction(
    payload: TransactionCreate,
    session: AsyncSession = Depends(get_session),
    llm: LLMClient = Depends(get_llm_client),
    embed_client: EmbeddingClient = Depends(get_embedding_client),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> TransactionOut:
    if idempotency_key:
        existing = await _find_by_idempotency_key(session, idempotency_key)
        if existing:
            # Same key seen before (e.g. a retried request) -- return the original
            # result instead of running the pipeline (and paying for LLM calls) again.
            return await _to_transaction_out(session, existing)

    transaction = Transaction(**payload.model_dump(), idempotency_key=idempotency_key)
    session.add(transaction)
    try:
        await session.commit()
    except IntegrityError:
        # Lost a race against a concurrent request using the same key -- defer to
        # whichever one won, rather than raising or double-processing.
        await session.rollback()
        if idempotency_key:
            existing = await _find_by_idempotency_key(session, idempotency_key)
            if existing:
                return await _to_transaction_out(session, existing)
        raise
    await session.refresh(transaction)

    await run_pipeline(session, llm, embed_client, transaction)
    return await _to_transaction_out(session, transaction)


@router.post("/simulate", response_model=TransactionOut)
async def simulate_transaction(
    profile: Literal["normal", "suspicious"] = Query("normal"),
    session: AsyncSession = Depends(get_session),
    llm: LLMClient = Depends(get_llm_client),
    embed_client: EmbeddingClient = Depends(get_embedding_client),
) -> TransactionOut:
    customers = (await session.execute(select(Customer))).scalars().all()
    merchants = (await session.execute(select(Merchant))).scalars().all()
    if not customers or not merchants:
        raise HTTPException(status_code=400, detail="No seed data found. Run the seed script first.")

    customer = random.choice(customers)
    devices = (await session.execute(select(Device).where(Device.customer_id == customer.id))).scalars().all()

    if profile == "suspicious":
        merchant = random.choice(merchants)
        amount = round(float(customer.avg_transaction_amount or 1000) * random.uniform(4, 9), 2)
        location = random.choice(["Unknown", "Foreign-IP-Region", customer.home_location + " (VPN)"])
        device_id = None  # forces "new device" signal
    else:
        merchant = random.choice(merchants)
        amount = round(float(customer.avg_transaction_amount or 1000) * random.uniform(0.6, 1.4), 2)
        location = customer.home_location
        device_id = devices[0].id if devices else None

    transaction = Transaction(
        customer_id=customer.id,
        merchant_id=merchant.id,
        device_id=device_id,
        amount=amount,
        currency="INR",
        location=location,
        status="processed",
    )
    session.add(transaction)
    await session.commit()
    await session.refresh(transaction)

    await run_pipeline(session, llm, embed_client, transaction)
    return await _to_transaction_out(session, transaction)


@router.get("", response_model=list[TransactionListItem])
async def list_transactions(
    status: str | None = Query(None, description="Filter by investigation status"),
    min_risk: int | None = Query(None, ge=0, le=100),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[TransactionListItem]:
    stmt = (
        select(Transaction, InvestigationRecord, Customer, Merchant)
        .join(InvestigationRecord, InvestigationRecord.transaction_id == Transaction.id, isouter=True)
        .join(Customer, Customer.id == Transaction.customer_id)
        .join(Merchant, Merchant.id == Transaction.merchant_id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
    )
    if status:
        stmt = stmt.where(InvestigationRecord.status == status)
    if min_risk is not None:
        stmt = stmt.where(InvestigationRecord.risk_score >= min_risk)

    rows = (await session.execute(stmt)).all()
    return [
        TransactionListItem(
            id=txn.id,
            customer_name=customer.name,
            merchant_name=merchant.name,
            amount=float(txn.amount),
            currency=txn.currency,
            location=txn.location,
            created_at=txn.created_at,
            risk_score=record.risk_score if record else None,
            recommended_action=record.recommended_action if record else None,
            status=record.status if record else None,
        )
        for txn, record, customer, merchant in rows
    ]


@router.get("/{transaction_id}", response_model=TransactionOut)
async def get_transaction(transaction_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> TransactionOut:
    transaction = await session.get(Transaction, transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return await _to_transaction_out(session, transaction)
