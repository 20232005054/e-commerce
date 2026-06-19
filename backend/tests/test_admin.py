"""管理员后台 API 测试"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DB = "postgresql+asyncpg://postgres:123456@localhost:5432/ecommerce_test"


async def _make_admin(username: str) -> str:
    """直接创建一个 admin 用户并返回 token（绕过注册接口）"""
    from app.models.user import User
    from app.core.security import hash_password, create_access_token

    engine = create_async_engine(TEST_DB, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                user = User(
                    username=username, email=f"{username}@test.com",
                    password_hash=hash_password("Abc@123456"), role="admin",
                )
                session.add(user)
                await session.flush()
                return create_access_token(user.id)
    finally:
        await engine.dispose()


@pytest.fixture
async def admin_token():
    return await _make_admin("adminuser")


@pytest.fixture
async def user_token(client):
    """普通用户 token"""
    await client.post("/api/auth/register", json={
        "username": "normaluser", "email": "normal@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    res = await client.post("/api/auth/login", json={
        "username": "normaluser", "password": "Abc@123456",
    })
    return res.json()["data"]["access_token"]


class TestAdminAuth:
    @pytest.mark.anyio
    async def test_normal_user_denied(self, client, user_token):
        """普通用户访问管理接口被拒"""
        res = await client.post("/api/admin/categories", json={
            "name": "test", "slug": "test",
        }, headers={"Authorization": f"Bearer {user_token}"})
        assert res.json()["code"] == 40300

    @pytest.mark.anyio
    async def test_no_token_denied(self, client):
        """无 Token 被拒"""
        res = await client.post("/api/admin/categories", json={
            "name": "test", "slug": "test",
        })
        assert res.json()["code"] == 40104


class TestCategoryCRUD:
    @pytest.mark.anyio
    async def test_create_category(self, client, admin_token):
        res = await client.post("/api/admin/categories", json={
            "name": "新分类", "slug": "new-cat",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["name"] == "新分类"

    @pytest.mark.anyio
    async def test_create_sub_category(self, client, admin_token):
        """创建子分类，验证 level 和 path"""
        # 先创建父分类
        r1 = await client.post("/api/admin/categories", json={
            "name": "父分类", "slug": "parent-cat",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        parent_id = r1.json()["data"]["id"]

        # 创建子分类
        r2 = await client.post("/api/admin/categories", json={
            "name": "子分类", "slug": "child-cat", "parent_id": parent_id,
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert r2.json()["code"] == 0

        # 验证树形
        res = await client.get("/api/categories")
        tree = res.json()["data"]
        parent = next(c for c in tree if c["id"] == parent_id)
        assert len(parent["children"]) >= 1
        assert parent["children"][0]["name"] == "子分类"

    @pytest.mark.anyio
    async def test_duplicate_slug(self, client, admin_token):
        await client.post("/api/admin/categories", json={
            "name": "唯一", "slug": "unique-slug",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        res = await client.post("/api/admin/categories", json={
            "name": "重复", "slug": "unique-slug",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["code"] == 40901

    @pytest.mark.anyio
    async def test_update_category(self, client, admin_token):
        r = await client.post("/api/admin/categories", json={
            "name": "旧名", "slug": "old-slug",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        cat_id = r.json()["data"]["id"]

        res = await client.put(f"/api/admin/categories/{cat_id}", json={
            "name": "新名", "is_visible": False,
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["code"] == 0
        assert res.json()["data"]["name"] == "新名"

    @pytest.mark.anyio
    async def test_delete_category(self, client, admin_token):
        r = await client.post("/api/admin/categories", json={
            "name": "待删", "slug": "to-delete",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        cat_id = r.json()["data"]["id"]

        res = await client.delete(f"/api/admin/categories/{cat_id}",
                                  headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["code"] == 0


class TestBrandCRUD:
    @pytest.mark.anyio
    async def test_create_brand(self, client, admin_token):
        res = await client.post("/api/admin/brands", json={
            "name": "Apple", "description": "苹果公司",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["code"] == 0

    @pytest.mark.anyio
    async def test_duplicate_brand(self, client, admin_token):
        await client.post("/api/admin/brands", json={"name": "Unique"},
                          headers={"Authorization": f"Bearer {admin_token}"})
        res = await client.post("/api/admin/brands", json={"name": "Unique"},
                                headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["code"] == 40901

    @pytest.mark.anyio
    async def test_update_brand(self, client, admin_token):
        r = await client.post("/api/admin/brands", json={"name": "OldBrand"},
                              headers={"Authorization": f"Bearer {admin_token}"})
        bid = r.json()["data"]["id"]

        res = await client.put(f"/api/admin/brands/{bid}", json={"name": "NewBrand"},
                               headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["data"]["name"] == "NewBrand"

    @pytest.mark.anyio
    async def test_delete_brand(self, client, admin_token):
        r = await client.post("/api/admin/brands", json={"name": "DeleteMe"},
                              headers={"Authorization": f"Bearer {admin_token}"})
        bid = r.json()["data"]["id"]

        res = await client.delete(f"/api/admin/brands/{bid}",
                                  headers={"Authorization": f"Bearer {admin_token}"})
        assert res.json()["code"] == 0
