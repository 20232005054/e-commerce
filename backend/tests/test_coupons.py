"""优惠券模块 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"


async def _seed_coupon():
    """创建一个活跃优惠券"""
    from datetime import datetime, timedelta, timezone
    from app.models.coupon import Coupon

    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                now = datetime.now(timezone.utc)
                coupon = Coupon(
                    name="满100减20", coupon_type="fixed",
                    threshold_amount=100.0, discount_value=20.0,
                    total_count=100, per_user_limit=1,
                    start_at=now - timedelta(days=1),
                    end_at=now + timedelta(days=7),
                    status="active",
                )
                session.add(coupon)
                await session.flush()
                return coupon.id
    finally:
        await engine.dispose()


@pytest.fixture
async def token(client):
    await client.post("/api/auth/register", json={
        "username": "cpuser", "email": "cp@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "cpuser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestCoupons:
    @pytest.mark.anyio
    async def test_list_available(self, client):
        await _seed_coupon()
        res = await client.get("/api/coupons")
        body = res.json()
        assert body["code"] == 0
        assert isinstance(body["data"], list)

    @pytest.mark.anyio
    async def test_claim_success(self, client, token):
        cid = await _seed_coupon()

        res = await client.post(f"/api/coupons/{cid}/claim",
                                headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        # 验证我的优惠券
        res2 = await client.get("/api/users/me/coupons",
                                headers={"Authorization": f"Bearer {token}"})
        items = res2.json()["data"]
        assert len(items) >= 1
        assert items[0]["coupon_id"] == cid

    @pytest.mark.anyio
    async def test_cannot_claim_twice(self, client, token):
        cid = await _seed_coupon()

        await client.post(f"/api/coupons/{cid}/claim",
                          headers={"Authorization": f"Bearer {token}"})
        res = await client.post(f"/api/coupons/{cid}/claim",
                                headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 40901  # 已领取

    @pytest.mark.anyio
    async def test_filter_by_status(self, client, token):
        cid = await _seed_coupon()
        await client.post(f"/api/coupons/{cid}/claim",
                          headers={"Authorization": f"Bearer {token}"})

        res = await client.get("/api/users/me/coupons?status=unused",
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0
        assert all(i["status"] == "unused" for i in res.json()["data"])
