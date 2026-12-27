"""Keep worker commits in a savepoint and roll back all test data."""
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker



@pytest.fixture
async def sessions(monkeypatch):
    from app.db.session import engine
    from app.workers import ingest_worker
    from app.services import notifications

    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            for module in (ingest_worker, notifications):
                monkeypatch.setattr(module, "AsyncSessionFactory", factory)
            try:
                yield factory
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()
