"""测试夹具 —— 极简版，每次只测一个模型"""
import asyncio
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB_URL = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


def _make_engine():
    return create_async_engine(TEST_DB_URL, echo=False)


@pytest.fixture
async def db():
    """每个测试独立的事务会话"""
    engine = _make_engine()
    from app.models import Base
    Base.registry.configure()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        # 确保 pgvector 扩展已启用（每个测试库只需执行一次，但重复执行无害）
        from sqlalchemy import text as _t
        await conn.execute(_t("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        async with session.begin():
            yield session
            await session.rollback()

    await engine.dispose()
