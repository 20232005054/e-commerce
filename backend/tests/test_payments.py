"""支付模块 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"
_seed_counter = 0


async def _create_order(client, token) -> tuple[int, str]:
    """辅助：走完整流程创建订单，返回 (order_id, pay_no)"""
    global _seed_counter; _seed_counter += 1; n = _seed_counter
    from app.models.product import Category, Product, ProductSku
    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                cat = Category(name=f"支付{n}", slug=f"pay-{n}", level=1, path=str(60 + n))
                session.add(cat); await session.flush()
                prod = Product(title=f"支付商品{n}", category_id=cat.id, category_name=f"支付{n}",
                               min_price=99.0, max_price=199.0)
                session.add(prod); await session.flush()
                sku = ProductSku(product_id=prod.id, spec_desc="默认", price=99.0, stock=5)
                session.add(sku); await session.flush()
                sku_id = sku.id
    finally:
        await engine.dispose()

    await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                      headers={"Authorization": f"Bearer {token}"})
    cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
    cart_id = cart_res.json()["data"]["items"][0]["id"]

    # 先创建地址
    addr_res = await client.post("/api/users/me/addresses", json={
        "receiver_name": "支付测试", "receiver_phone": "13800000000",
        "province": "上海", "city": "上海", "district": "浦东", "detail": "测试",
    }, headers={"Authorization": f"Bearer {token}"})
    addr_id = addr_res.json()["data"]["id"]

    create_res = await client.post("/api/orders", json={
        "address_id": addr_id, "cart_item_ids": [cart_id],
    }, headers={"Authorization": f"Bearer {token}"})
    order_id = create_res.json()["data"]["order_id"]

    # 从订单详情获取 pay_no
    detail = await client.get(f"/api/orders/{order_id}", headers={"Authorization": f"Bearer {token}"})
    pay_no = detail.json()["data"]["payment"]["pay_no"]
    return order_id, pay_no


@pytest.fixture
async def token(client):
    await client.post("/api/auth/register", json={
        "username": "payuser", "email": "pay@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "payuser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestPayment:
    @pytest.mark.anyio
    async def test_pay_success(self, client, token):
        order_id, pay_no = await _create_order(client, token)

        res = await client.post(f"/api/orders/{order_id}/pay",
                                json={"pay_method": "mock"},
                                headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "success"

        # 订单状态变为 paid
        detail = await client.get(f"/api/orders/{order_id}",
                                  headers={"Authorization": f"Bearer {token}"})
        assert detail.json()["data"]["status"] == "paid"

    @pytest.mark.anyio
    async def test_cannot_pay_twice(self, client, token):
        order_id, pay_no = await _create_order(client, token)

        await client.post(f"/api/orders/{order_id}/pay",
                          json={"pay_method": "mock"},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.post(f"/api/orders/{order_id}/pay",
                                json={"pay_method": "mock"},
                                headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40400  # 订单已支付

    @pytest.mark.anyio
    async def test_query_payment(self, client, token):
        order_id, pay_no = await _create_order(client, token)

        await client.post(f"/api/orders/{order_id}/pay",
                          json={"pay_method": "mock"},
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.get(f"/api/payments/{pay_no}",
                               headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "success"

    @pytest.mark.anyio
    async def test_need_auth(self, client):
        res = await client.post("/api/orders/1/pay", json={"pay_method": "mock"})
        assert res.json()["code"] == 40104
