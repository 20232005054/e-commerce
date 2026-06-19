"""用户模块 API 测试"""
import pytest


@pytest.fixture
async def token(client):
    """前置：注册 + 登录，返回 access_token"""
    await client.post("/api/auth/register", json={
        "username": "usertest", "email": "usertest@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "usertest", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestProfile:
    @pytest.mark.anyio
    async def test_get_me(self, client, token):
        res = await client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "usertest"
        assert body["data"]["email"] == "usertest@test.com"

    @pytest.mark.anyio
    async def test_get_me_no_token(self, client):
        res = await client.get("/api/users/me")
        assert res.json()["code"] == 40104  # NotAuthenticated

    @pytest.mark.anyio
    async def test_update_me(self, client, token):
        res = await client.put("/api/users/me", json={
            "nickname": "测试昵称", "gender": 1,
        }, headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["nickname"] == "测试昵称"
        assert body["data"]["gender"] == 1

    @pytest.mark.anyio
    async def test_update_me_bad_token(self, client):
        res = await client.put("/api/users/me", json={"nickname": "x"},
                                headers={"Authorization": "Bearer badtoken"})
        assert res.json()["code"] == 40103  # TokenInvalid


class TestAddresses:
    @pytest.mark.anyio
    async def test_create_address(self, client, token):
        res = await client.post("/api/users/me/addresses", json={
            "receiver_name": "张三", "receiver_phone": "13800138000",
            "province": "浙江", "city": "杭州",
            "district": "西湖", "detail": "文三路 123 号",
            "is_default": True,
        }, headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["receiver_name"] == "张三"
        assert body["data"]["is_default"] is True

    @pytest.mark.anyio
    async def test_list_addresses(self, client, token):
        await client.post("/api/users/me/addresses", json={
            "receiver_name": "李四", "receiver_phone": "13900001111",
            "province": "北京", "city": "北京",
            "district": "朝阳", "detail": "xxx",
        }, headers={"Authorization": f"Bearer {token}"})
        res = await client.get("/api/users/me/addresses",
                               headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert len(body["data"]) >= 1

    @pytest.mark.anyio
    async def test_default_cleared_on_new_default(self, client, token):
        """新增默认地址时应清除旧默认"""
        # 第一个设为默认
        r1 = await client.post("/api/users/me/addresses", json={
            "receiver_name": "默认1", "receiver_phone": "13800000001",
            "province": "浙江", "city": "杭州",
            "district": "西湖", "detail": "A", "is_default": True,
        }, headers={"Authorization": f"Bearer {token}"})
        # 第二个也设为默认
        r2 = await client.post("/api/users/me/addresses", json={
            "receiver_name": "默认2", "receiver_phone": "13800000002",
            "province": "广东", "city": "广州",
            "district": "天河", "detail": "B", "is_default": True,
        }, headers={"Authorization": f"Bearer {token}"})

        # 检查列表
        res = await client.get("/api/users/me/addresses",
                               headers={"Authorization": f"Bearer {token}"})
        addrs = res.json()["data"]
        addr1 = next(a for a in addrs if a["id"] == r1.json()["data"]["id"])
        addr2 = next(a for a in addrs if a["id"] == r2.json()["data"]["id"])
        assert addr1["is_default"] is False  # 被清除
        assert addr2["is_default"] is True    # 新默认

    @pytest.mark.anyio
    async def test_update_address(self, client, token):
        r = await client.post("/api/users/me/addresses", json={
            "receiver_name": "王五", "receiver_phone": "13800000003",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "C",
        }, headers={"Authorization": f"Bearer {token}"})
        addr_id = r.json()["data"]["id"]

        res = await client.put(f"/api/users/me/addresses/{addr_id}", json={
            "receiver_name": "王五改", "address_tag": "公司",
        }, headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["receiver_name"] == "王五改"
        assert body["data"]["address_tag"] == "公司"

    @pytest.mark.anyio
    async def test_delete_address(self, client, token):
        r = await client.post("/api/users/me/addresses", json={
            "receiver_name": "删除", "receiver_phone": "13800000004",
            "province": "北京", "city": "北京",
            "district": "西城", "detail": "D",
        }, headers={"Authorization": f"Bearer {token}"})
        addr_id = r.json()["data"]["id"]

        res = await client.delete(f"/api/users/me/addresses/{addr_id}",
                                  headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        # 列表里不再出现
        res2 = await client.get("/api/users/me/addresses",
                                headers={"Authorization": f"Bearer {token}"})
        ids = [a["id"] for a in res2.json()["data"]]
        assert addr_id not in ids

    @pytest.mark.anyio
    async def test_set_default(self, client, token):
        r = await client.post("/api/users/me/addresses", json={
            "receiver_name": "非默认", "receiver_phone": "13800000005",
            "province": "a", "city": "b", "district": "c", "detail": "d",
        }, headers={"Authorization": f"Bearer {token}"})
        addr_id = r.json()["data"]["id"]

        res = await client.put(f"/api/users/me/addresses/{addr_id}/default",
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

        res2 = await client.get("/api/users/me/addresses",
                                headers={"Authorization": f"Bearer {token}"})
        addr = next(a for a in res2.json()["data"] if a["id"] == addr_id)
        assert addr["is_default"] is True
