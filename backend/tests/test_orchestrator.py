import uuid
from datetime import datetime, timedelta, timezone

from app.agents.orchestrator import run_pipeline
from app.llm.client import MockLLMClient
from app.llm.embeddings import MockEmbeddings
from app.models.customer import Customer
from app.models.merchant import Merchant
from app.models.transaction import Transaction


async def test_pipeline_holds_a_high_risk_transaction(db_session):
    now = datetime.now(timezone.utc)

    customer = Customer(
        id=uuid.uuid4(), name="Pipeline Customer", email="p@example.com",
        home_location="Chennai", account_created_at=now - timedelta(days=300),
        avg_transaction_amount=1000,
    )
    merchant = Merchant(
        id=uuid.uuid4(), name="Pipeline Merchant", category="crypto",
        dispute_rate=0.2, avg_transaction_amount=1000, risk_tier="high",
    )
    db_session.add_all([customer, merchant])
    await db_session.flush()

    txn = Transaction(
        id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
        device_id=None, amount=8500, currency="INR", location="Unknown",
        status="processed", created_at=now,
    )
    db_session.add(txn)
    await db_session.flush()

    record = await run_pipeline(db_session, MockLLMClient(), MockEmbeddings(), txn)

    assert record.risk_score >= 75
    assert record.recommended_action == "hold"
    assert record.status == "pending_review"
    assert record.investigation_narrative is not None
    assert len(record.explanation) > 0


async def test_pipeline_approves_a_typical_transaction(db_session):
    now = datetime.now(timezone.utc)

    customer = Customer(
        id=uuid.uuid4(), name="Regular Customer", email="r@example.com",
        home_location="Kochi", account_created_at=now - timedelta(days=300),
        avg_transaction_amount=1000,
    )
    merchant = Merchant(
        id=uuid.uuid4(), name="Regular Merchant", category="grocery",
        dispute_rate=0.0, avg_transaction_amount=1000, risk_tier="standard",
    )
    db_session.add_all([customer, merchant])
    await db_session.flush()

    # Establish a baseline so the amount ratio comes out near 1.0.
    for i in range(4):
        db_session.add(
            Transaction(
                id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
                amount=1000, currency="INR", location="Kochi", status="processed",
                created_at=now - timedelta(days=5 + i),
            )
        )
    await db_session.flush()

    txn = Transaction(
        id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
        device_id=None, amount=1050, currency="INR", location="Kochi",
        status="processed", created_at=now,
    )
    db_session.add(txn)
    await db_session.flush()

    record = await run_pipeline(db_session, MockLLMClient(), MockEmbeddings(), txn)

    assert record.recommended_action == "approve"
    assert record.status == "approved"
    assert record.investigation_narrative is None  # below investigation threshold
