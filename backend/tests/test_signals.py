import uuid
from datetime import datetime, timedelta, timezone

from app.agents.signals import extract_signals
from app.models.customer import Customer
from app.models.device import Device
from app.models.merchant import Merchant
from app.models.transaction import Transaction


async def test_extract_signals_flags_new_device_and_amount_spike(db_session):
    now = datetime.now(timezone.utc)

    customer = Customer(
        id=uuid.uuid4(), name="Test Customer", email="t@example.com",
        home_location="Mumbai", account_created_at=now - timedelta(days=200),
        avg_transaction_amount=1000,
    )
    merchant = Merchant(
        id=uuid.uuid4(), name="Test Merchant", category="ecommerce",
        dispute_rate=0.02, avg_transaction_amount=1200, risk_tier="standard",
    )
    db_session.add_all([customer, merchant])
    await db_session.flush()

    # Historical baseline transactions around 1000.
    for i in range(5):
        db_session.add(
            Transaction(
                id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
                amount=1000 + i * 10, currency="INR", location="Mumbai",
                status="processed", created_at=now - timedelta(days=10 + i),
            )
        )
    await db_session.flush()

    new_device = Device(
        id=uuid.uuid4(), customer_id=customer.id, fingerprint="new-fp",
        first_seen_at=now - timedelta(seconds=5), is_trusted=False,
    )
    db_session.add(new_device)
    await db_session.flush()

    suspicious_txn = Transaction(
        id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
        device_id=new_device.id, amount=8500, currency="INR", location="Delhi",
        status="processed", created_at=now,
    )
    db_session.add(suspicious_txn)
    await db_session.flush()

    signals = await extract_signals(db_session, suspicious_txn)

    assert signals.amount_ratio > 5
    assert signals.is_new_device is True
    assert signals.location_changed is True
    assert signals.merchant_dispute_rate == 0.02


async def test_extract_signals_counts_recent_failed_attempts(db_session):
    now = datetime.now(timezone.utc)

    customer = Customer(
        id=uuid.uuid4(), name="Failing Customer", email="f@example.com",
        home_location="Pune", account_created_at=now - timedelta(days=100),
        avg_transaction_amount=500,
    )
    merchant = Merchant(
        id=uuid.uuid4(), name="Another Merchant", category="grocery",
        dispute_rate=0.0, avg_transaction_amount=500, risk_tier="standard",
    )
    db_session.add_all([customer, merchant])
    await db_session.flush()

    for i in range(3):
        db_session.add(
            Transaction(
                id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
                amount=500, currency="INR", location="Pune", status="failed",
                created_at=now - timedelta(minutes=5 + i),
            )
        )
    await db_session.flush()

    final_txn = Transaction(
        id=uuid.uuid4(), customer_id=customer.id, merchant_id=merchant.id,
        amount=520, currency="INR", location="Pune", status="processed", created_at=now,
    )
    db_session.add(final_txn)
    await db_session.flush()

    signals = await extract_signals(db_session, final_txn)

    assert signals.recent_failed_attempts == 3
    assert signals.velocity_last_hour == 4
