"""评价模块 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"
_seed_counter = 0


async def _create_paid_order(client, token) -> tuple[int, int, int]:
    """创建已支付订单，返回 (order_id, product_id, sku_id)"""
    global _seed_counter; _seed_counter += 1; n = _seed_counter
    from app.models.product import Category, Product, ProductSku
    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                cat = Category(name=f"评价{n}", slug=f"review-{n}", level=1, path=str(50+n))
                session.add(cat); await session.flush()
                prod = Product(title=f"评价商品{n}", category_id=cat.id,
                               category_name=f"评价{n}", min_price=99.0, max_price=199.0)
                session.add(prod); await session.flush()
                sku = ProductSku(product_id=prod.id, spec_desc="默认", price=99.0, stock=5)
                session.add(sku); await session.flush()
                pid, sid = prod.id, sku.id
    finally:
        await engine.dispose()

    # 加购
    await client.post("/api/cart/items", json={"sku_id": sid, "quantity": 1},
                      headers={"Authorization": f"Bearer {token}"})
    cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
    cart_id = cart_res.json()["data"]["items"][0]["id"]

    # 地址
    addr_res = await client.post("/api/users/me/addresses", json={
        "receiver_name":"评","receiver_phone":"13800001111","province":"a","city":"b","district":"c","detail":"d",
    }, headers={"Authorization": f"Bearer {token}"})
    addr_id = addr_res.json()["data"]["id"]

    # 下单
    order_res = await client.post("/api/orders", json={
        "address_id": addr_id, "cart_item_ids": [cart_id],
    }, headers={"Authorization": f"Bearer {token}"})
    oid = order_res.json()["data"]["order_id"]

    # 支付
    await client.post(f"/api/orders/{oid}/pay", json={"pay_method": "mock"},
                      headers={"Authorization": f"Bearer {token}"})

    return oid, pid, sid


@pytest.fixture
async def token(client):
    await client.post("/api/auth/register", json={
        "username": "rvuser", "email": "rv@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "rvuser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestReviews:
    @pytest.mark.anyio
    async def test_create_review(self, client, token):
        order_id, product_id, sku_id = await _create_paid_order(client, token)

        res = await client.post(f"/api/products/{product_id}/reviews", json={
            "order_id": order_id, "sku_id": sku_id, "rating": 5,
            "content": "非常好用！",
        }, headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

    @pytest.mark.anyio
    async def test_no_duplicate_review(self, client, token):
        order_id, product_id, sku_id = await _create_paid_order(client, token)

        await client.post(f"/api/products/{product_id}/reviews", json={
            "order_id": order_id, "sku_id": sku_id, "rating": 4,
        }, headers={"Authorization": f"Bearer {token}"})

        res = await client.post(f"/api/products/{product_id}/reviews", json={
            "order_id": order_id, "sku_id": sku_id, "rating": 5,
        }, headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40901  # 已评价

    @pytest.mark.anyio
    async def test_list_reviews_with_stats(self, client, token):
        order_id, product_id, sku_id = await _create_paid_order(client, token)

        await client.post(f"/api/products/{product_id}/reviews", json={
            "order_id": order_id, "sku_id": sku_id, "rating": 5,
            "content": "好评！",
        }, headers={"Authorization": f"Bearer {token}"})

        res = await client.get(f"/api/products/{product_id}/reviews")
        body = res.json()
        assert body["code"] == 0
        assert len(body["data"]["items"]) >= 1
        assert body["data"]["rating_stats"]["avg"] > 0
        assert "5" in body["data"]["rating_stats"]["counts"]

    @pytest.mark.anyio
    async def test_review_updates_product_stats(self, client, token):
        """评价后商品评分和评论数更新"""
        order_id, product_id, sku_id = await _create_paid_order(client, token)

        await client.post(f"/api/products/{product_id}/reviews", json={
            "order_id": order_id, "sku_id": sku_id, "rating": 4,
        }, headers={"Authorization": f"Bearer {token}"})

        # 查商品详情验证
        res = await client.get(f"/api/products/{product_id}")
        data = res.json()["data"]
        assert data["review_count"] >= 1
        assert data["avg_rating"] > 0

    @pytest.mark.anyio
    async def test_need_auth(self, client):
        res = await client.post("/api/products/1/reviews", json={
            "order_id": 1, "sku_id": 1, "rating": 3,
        })
        assert res.json()["code"] == 40104
