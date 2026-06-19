"""订单模块 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"
_seed_counter = 0


async def _seed_sku():
    global _seed_counter
    _seed_counter += 1
    n = _seed_counter
    from app.models.product import Category, Product, ProductSku
    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                cat = Category(name=f"订单{n}", slug=f"order-{n}", level=1, path=str(70 + n))
                session.add(cat)
                await session.flush()
                prod = Product(title=f"订单商品{n}", category_id=cat.id,
                               category_name=f"订单{n}", min_price=199.0, max_price=299.0)
                session.add(prod)
                await session.flush()
                sku = ProductSku(product_id=prod.id, spec_desc="默认", price=199.0, stock=5)
                session.add(sku)
                await session.flush()
                return sku.id
    finally:
        await engine.dispose()


@pytest.fixture
async def token(client):
    await client.post("/api/auth/register", json={
        "username": "orderuser", "email": "order@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "orderuser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


@pytest.fixture
async def addr_id(client, token):
    """创建测试地址"""
    res = await client.post("/api/users/me/addresses", json={
        "receiver_name": "收货人", "receiver_phone": "13800001111",
        "province": "浙江", "city": "杭州",
        "district": "西湖", "detail": "测试路 1 号",
    }, headers={"Authorization": f"Bearer {token}"})
    return res.json()["data"]["id"]


class TestCreateOrder:
    @pytest.mark.anyio
    async def test_create_order_success(self, client, token, addr_id):
        sku_id = await _seed_sku()
        # 加入购物车
        r = await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 2},
                              headers={"Authorization": f"Bearer {token}"})
        cart_item_id = None
        # 获取购物车项 ID
        cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        cart_item_id = cart_res.json()["data"]["items"][0]["id"]

        # 下单
        res = await client.post("/api/orders", json={
            "address_id": addr_id, "cart_item_ids": [cart_item_id],
        }, headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["order_no"]
        assert body["data"]["pay_amount"] == 398.0  # 199*2

        # 购物车已清空
        cart_res2 = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        assert len(cart_res2.json()["data"]["items"]) == 0

    @pytest.mark.anyio
    async def test_insufficient_stock(self, client, token, addr_id):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        cart_item_id = cart_res.json()["data"]["items"][0]["id"]

        # 直接 SQL 把库存改为 0
        engine = create_async_engine(TEST_DB, echo=False)
        factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with factory() as session:
            async with session.begin():
                from app.models.product import ProductSku
                from sqlalchemy import update
                await session.execute(update(ProductSku).where(ProductSku.id == sku_id).values(stock=0))
        await engine.dispose()

        res = await client.post("/api/orders", json={
            "address_id": addr_id, "cart_item_ids": [cart_item_id],
        }, headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40902  # InsufficientStock


class TestOrderListAndDetail:
    @pytest.mark.anyio
    async def test_list_orders(self, client, token, addr_id):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        cart_id = cart_res.json()["data"]["items"][0]["id"]

        await client.post("/api/orders", json={
            "address_id": addr_id, "cart_item_ids": [cart_id],
        }, headers={"Authorization": f"Bearer {token}"})

        res = await client.get("/api/orders", headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["total"] >= 1
        assert body["data"]["items"][0]["status"] == "pending_pay"

    @pytest.mark.anyio
    async def test_order_detail(self, client, token, addr_id):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        cart_id = cart_res.json()["data"]["items"][0]["id"]

        create_res = await client.post("/api/orders", json={
            "address_id": addr_id, "cart_item_ids": [cart_id],
        }, headers={"Authorization": f"Bearer {token}"})
        order_id = create_res.json()["data"]["order_id"]

        res = await client.get(f"/api/orders/{order_id}",
                               headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["items"]  # 有订单明细
        assert body["data"]["payment"] is not None  # 有支付记录
        assert len(body["data"]["status_logs"]) >= 1  # 有状态日志


class TestOrderActions:
    @pytest.mark.anyio
    async def test_cancel_order(self, client, token, addr_id):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        cart_id = cart_res.json()["data"]["items"][0]["id"]

        create_res = await client.post("/api/orders", json={
            "address_id": addr_id, "cart_item_ids": [cart_id],
        }, headers={"Authorization": f"Bearer {token}"})
        order_id = create_res.json()["data"]["order_id"]

        res = await client.put(f"/api/orders/{order_id}/cancel",
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        # 验证状态
        detail = await client.get(f"/api/orders/{order_id}",
                                  headers={"Authorization": f"Bearer {token}"})
        assert detail.json()["data"]["status"] == "cancelled"

    @pytest.mark.anyio
    async def test_cannot_cancel_paid_order(self, client, token, addr_id):
        sku_id = await _seed_sku()
        await client.post("/api/cart/items", json={"sku_id": sku_id, "quantity": 1},
                          headers={"Authorization": f"Bearer {token}"})
        cart_res = await client.get("/api/cart", headers={"Authorization": f"Bearer {token}"})
        cart_id = cart_res.json()["data"]["items"][0]["id"]

        create_res = await client.post("/api/orders", json={
            "address_id": addr_id, "cart_item_ids": [cart_id],
        }, headers={"Authorization": f"Bearer {token}"})
        order_id = create_res.json()["data"]["order_id"]

        # SQL 直接改状态为 paid
        engine = create_async_engine(TEST_DB, echo=False)
        factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with factory() as session:
            async with session.begin():
                from app.models.order import Order as OrderModel
                from sqlalchemy import update
                await session.execute(update(OrderModel).where(OrderModel.id == order_id).values(status="paid"))
        await engine.dispose()

        res = await client.put(f"/api/orders/{order_id}/cancel",
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40400  # "只能取消待付款的订单"

    @pytest.mark.anyio
    async def test_need_auth(self, client):
        res = await client.get("/api/orders")
        assert res.json()["code"] == 40104
