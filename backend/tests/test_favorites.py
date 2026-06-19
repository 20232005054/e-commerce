"""收藏模块 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"


_seed_counter = 0


async def _seed_product():
    """在测试库中创建一个商品（独立 session，唯一 slug 防冲突）"""
    global _seed_counter
    _seed_counter += 1
    n = _seed_counter

    from app.models.product import Category, Product

    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with factory() as session:
            async with session.begin():
                cat = Category(name=f"手机{n}", slug=f"phone-test-{n}", level=1, path=str(90 + n))
                session.add(cat)
                await session.flush()

                product = Product(
                    title=f"测试手机{n}",
                    category_id=cat.id,
                    category_name=f"手机{n}",
                    min_price=2999.0,
                    max_price=5999.0,
                )
                session.add(product)
                await session.flush()
                return product.id
    finally:
        await engine.dispose()


@pytest.fixture
async def token(client):
    """登录获取 token"""
    await client.post("/api/auth/register", json={
        "username": "favuser", "email": "fav@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "favuser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestFavorites:
    @pytest.mark.anyio
    async def test_list_empty(self, client, token):
        res = await client.get("/api/favorites", headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0
        assert isinstance(res.json()["data"], list)

    @pytest.mark.anyio
    async def test_add_and_list(self, client, token):
        pid = await _seed_product()
        # 添加收藏
        res = await client.post("/api/favorites", json={"product_id": pid},
                                headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["product_id"] == pid

        # 列表应含该收藏
        res2 = await client.get("/api/favorites", headers={"Authorization": f"Bearer {token}"})
        items = res2.json()["data"]
        assert len(items) == 1
        assert items[0]["product_id"] == pid

    @pytest.mark.anyio
    async def test_duplicate(self, client, token):
        pid = await _seed_product()
        await client.post("/api/favorites", json={"product_id": pid},
                          headers={"Authorization": f"Bearer {token}"})
        res = await client.post("/api/favorites", json={"product_id": pid},
                                headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40901

    @pytest.mark.anyio
    async def test_remove(self, client, token):
        pid = await _seed_product()
        await client.post("/api/favorites", json={"product_id": pid},
                          headers={"Authorization": f"Bearer {token}"})
        res = await client.delete(f"/api/favorites/{pid}",
                                  headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        # 列表为空
        res2 = await client.get("/api/favorites", headers={"Authorization": f"Bearer {token}"})
        assert len(res2.json()["data"]) == 0

    @pytest.mark.anyio
    async def test_remove_not_exist(self, client, token):
        res = await client.delete("/api/favorites/99999",
                                  headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40400

    @pytest.mark.anyio
    async def test_need_auth(self, client):
        res = await client.get("/api/favorites")
        assert res.json()["code"] == 40104
