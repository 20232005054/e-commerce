"""购物车模块 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"
_seed_counter = 0


async def _seed_sku():
    """创建商品+SKU 返回 sku_id"""
    global _seed_counter
    _seed_counter += 1
    n = _seed_counter

    from app.models.product import Category, Product, ProductSku

    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                cat = Category(name=f"cart{n}", slug=f"cart-{n}", level=1, path=str(80 + n))
                session.add(cat)
                await session.flush()

                prod = Product(
                    title=f"商品{n}", category_id=cat.id, category_name=f"cart{n}",
                    min_price=99.0, max_price=199.0,
                )
                session.add(prod)
                await session.flush()

                sku = ProductSku(product_id=prod.id, spec_desc="默认", price=99.0, stock=10)
                session.add(sku)
                await session.flush()
                return sku.id
    finally:
        await engine.dispose()


@pytest.fixture
async def token(client):
    await client.post("/api/auth/register", json={
        "username": "cartuser", "email": "cart@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "cartuser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestCart:
    @pytest.mark.anyio
    async def test_add_item(self, client, token):
        sku_id = await _seed_sku()
        res = await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 2},
                                headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        # 列表验证
        res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        body = res2.json()
        assert body["code"] == 0
        assert len(body["data"]["items"]) == 1
        assert body["data"]["items"][0]["quantity"] == 2
        assert body["data"]["total_count"] == 2

    @pytest.mark.anyio
    async def test_add_same_sku_increments(self, client, token):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 3},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        items = res.json()["data"]["items"]
        assert len(items) == 1  # 未产生新记录
        assert items[0]["quantity"] == 4  # 1+3

    @pytest.mark.anyio
    async def test_update_quantity(self, client, token):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 5},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.put(f"/api/cart/items/{sku_id}", json={"quantity": 3},
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        assert res2.json()["data"]["items"][0]["quantity"] == 3

    @pytest.mark.anyio
    async def test_update_to_zero_removes(self, client, token):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.put(f"/api/cart/items/{sku_id}", json={"quantity": 0},
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        assert len(res2.json()["data"]["items"]) == 0

    @pytest.mark.anyio
    async def test_toggle_select(self, client, token):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.put(f"/api/cart/items/{sku_id}/select", json={"is_selected": False},
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        assert res2.json()["data"]["items"][0]["is_selected"] is False

    @pytest.mark.anyio
    async def test_delete_item(self, client, token):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.delete(f"/api/cart/items/{sku_id}",
                                  headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        assert len(res2.json()["data"]["items"]) == 0

    @pytest.mark.anyio
    async def test_clear_selected(self, client, token):
        s1 = await _seed_sku()
        s2 = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": s1, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        await client.post("/api/cart/items", json={"sku_id": s2, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        # 取消勾选 s2
        await client.put(f"/api/cart/items/{s2}/select", json={"is_selected": False},
                         headers={"Authorization": f"Bearer {token}"})

        # 清空已勾选（只删 s1）
        res = await client.delete("/api/cart/items",
                                  headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        # s2 还在
        res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        items = res2.json()["data"]["items"]
        assert len(items) == 1
        assert items[0]["sku_id"] == s2

    @pytest.mark.anyio
    async def test_need_auth(self, client):
        res = await client.get("/api/cart")
        assert res.json()["code"] == 40104
