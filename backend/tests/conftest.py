"""测试夹具"""
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text as sql_text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB_URL = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


def _make_engine():
    return create_async_engine(TEST_DB_URL, echo=False)


# ---- 纯 ORM 测试用 ----
@pytest.fixture
async def db():
    """独立事务会话 — 用于直接测 ORM"""
    engine = _make_engine()
    from app.models import Base
    Base.registry.configure()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        async with session.begin():
            yield session
            await session.rollback()
    await engine.dispose()


# ---- API 测试用 ----
@pytest.fixture
async def client():
    """FastAPI 测试客户端 — 用于测 HTTP 接口"""
    engine = _make_engine()
    from app.models import Base
    Base.registry.configure()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    from app.main import app
    from app.core.database import get_db

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    await engine.dispose()
