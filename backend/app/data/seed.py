"""Populates Postgres with synthetic customers/merchants/devices/transactions
and embeds the RAG corpus (fraud cases + risk policy docs).

Run with: python -m app.data.seed
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import Base, engine, async_session_maker
from app.data.synthetic import (
    FRAUD_CASES,
    RISK_POLICIES,
    generate_customers,
    generate_devices,
    generate_merchants,
    generate_transactions,
)
from app.llm.embeddings import get_embedding_client
from app.models.customer import Customer
from app.models.device import Device
from app.models.fraud_case import FraudCase
from app.models.merchant import Merchant
from app.models.risk_policy import RiskPolicyDoc
from app.models.transaction import Transaction

NUM_CUSTOMERS = 40


async def init_schema() -> None:
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)


async def seed_transactional_data(session: AsyncSession) -> None:
    customers = generate_customers(NUM_CUSTOMERS)
    merchants = generate_merchants()
    devices = generate_devices(customers)
    transactions = generate_transactions(customers, merchants, devices)

    session.add_all(Customer(**c) for c in customers)
    session.add_all(Merchant(**m) for m in merchants)
    await session.flush()

    session.add_all(Device(**d) for d in devices)
    await session.flush()

    session.add_all(Transaction(**t) for t in transactions)
    await session.commit()

    print(f"Seeded {len(customers)} customers, {len(merchants)} merchants, "
          f"{len(devices)} devices, {len(transactions)} transactions.")


async def seed_rag_corpus(session: AsyncSession) -> None:
    embed_client = get_embedding_client()

    for case in FRAUD_CASES:
        embedding = await embed_client.embed(f"{case['title']}. {case['description']}")
        session.add(FraudCase(**case, embedding=embedding))

    for policy in RISK_POLICIES:
        embedding = await embed_client.embed(f"{policy['title']}. {policy['content']}")
        session.add(RiskPolicyDoc(**policy, embedding=embedding))

    await session.commit()
    print(f"Embedded {len(FRAUD_CASES)} fraud cases and {len(RISK_POLICIES)} risk policy docs.")


async def main() -> None:
    await init_schema()
    async with async_session_maker() as session:
        await seed_transactional_data(session)
        await seed_rag_corpus(session)


if __name__ == "__main__":
    asyncio.run(main())
