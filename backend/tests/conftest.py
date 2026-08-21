"""DB-backed tests need a real Postgres with pgvector (see docker-compose.yml).
If it's not reachable, those tests skip cleanly rather than failing -- the
mock-only tests (signal math, decision thresholds) never touch a DB at all.
"""

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.db import Base

settings = get_settings()


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.connect():
            pass
    except Exception:
        pytest.skip("Postgres not reachable at DATABASE_URL; skipping DB-backed test.")
        return

    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
