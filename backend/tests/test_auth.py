"""认证模块 API 测试"""
import pytest


class TestRegister:
    @pytest.mark.anyio
    async def test_success(self, client):
        res = await client.post("/api/auth/register", json={
            "username": "alice", "email": "alice@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "alice"

    @pytest.mark.anyio
    async def test_duplicate_username(self, client):
        await client.post("/api/auth/register", json={
            "username": "bob", "email": "bob1@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })
        res = await client.post("/api/auth/register", json={
            "username": "bob", "email": "bob2@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })
        body = res.json()
        assert body["code"] == 40901

    @pytest.mark.anyio
    async def test_duplicate_email(self, client):
        await client.post("/api/auth/register", json={
            "username": "carol1", "email": "carol@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })
        res = await client.post("/api/auth/register", json={
            "username": "carol2", "email": "carol@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })
        assert res.json()["code"] == 40901

    @pytest.mark.anyio
    async def test_short_username(self, client):
        res = await client.post("/api/auth/register", json={
            "username": "ab", "email": "test@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })
        assert res.json()["code"] == 40000

    @pytest.mark.anyio
    async def test_short_password(self, client):
        res = await client.post("/api/auth/register", json={
            "username": "testuser", "email": "test@test.com",
            "password": "123", "confirm_password": "123",
        })
        assert res.json()["code"] == 40000

    @pytest.mark.anyio
    async def test_password_mismatch(self, client):
        res = await client.post("/api/auth/register", json={
            "username": "testuser", "email": "test@test.com",
            "password": "Abc@123456", "confirm_password": "Different",
        })
        assert res.json()["code"] == 40000


class TestLogin:
    @pytest.fixture
    async def _user(self, client):
        """前置：注册一个测试用户"""
        await client.post("/api/auth/register", json={
            "username": "luna", "email": "luna@test.com",
            "password": "Abc@123456", "confirm_password": "Abc@123456",
        })

    @pytest.mark.anyio
    async def test_success(self, client, _user):
        res = await client.post("/api/auth/login", json={
            "username": "luna", "password": "Abc@123456",
        })
        body = res.json()
        assert body["code"] == 0
        assert "access_token" in body["data"]
        assert body["data"]["user"]["username"] == "luna"

    @pytest.mark.anyio
    async def test_email_login(self, client, _user):
        res = await client.post("/api/auth/login", json={
            "username": "luna@test.com", "password": "Abc@123456",
        })
        assert res.json()["code"] == 0

    @pytest.mark.anyio
    async def test_wrong_password(self, client, _user):
        res = await client.post("/api/auth/login", json={
            "username": "luna", "password": "WrongPass",
        })
        assert res.json()["code"] == 40101

    @pytest.mark.anyio
    async def test_nonexistent_user(self, client):
        res = await client.post("/api/auth/login", json={
            "username": "ghost", "password": "Abc@123456",
        })
        assert res.json()["code"] == 40101
