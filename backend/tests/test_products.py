"""商品模块 API 测试

测试策略：
- 公开接口不强制数据存在，验证返回格式和边界情况
- 有数据场景用 db 夹具造数据 + client 夹具调 API 的组合方式
"""
import pytest


class TestCategories:
    @pytest.mark.anyio
    async def test_empty_returns_list(self, client):
        res = await client.get("/api/categories")
        body = res.json()
        assert body["code"] == 0
        assert isinstance(body["data"], list)


class TestBrands:
    @pytest.mark.anyio
    async def test_empty_returns_list(self, client):
        res = await client.get("/api/brands")
        body = res.json()
        assert body["code"] == 0
        assert isinstance(body["data"], list)


class TestProducts:
    @pytest.mark.anyio
    async def test_list_products_empty(self, client):
        """空数据库返回标准分页格式"""
        res = await client.get("/api/products")
        body = res.json()
        assert body["code"] == 0
        assert body["data"]["items"] == []
        assert body["data"]["total"] == 0
        assert body["data"]["page"] == 1
        assert body["data"]["page_size"] == 20

    @pytest.mark.anyio
    async def test_list_pagination_params(self, client):
        res = await client.get("/api/products?page=2&page_size=5")
        assert res.json()["code"] == 0

    @pytest.mark.anyio
    async def test_list_with_filters(self, client):
        res = await client.get(
            "/api/products?keyword=手机&min_price=1000&max_price=5000"
            "&sort=sales_count&order=desc&is_new=true"
        )
        assert res.json()["code"] == 0

    @pytest.mark.anyio
    async def test_product_not_found(self, client):
        res = await client.get("/api/products/99999")
        assert res.json()["code"] == 40400

    @pytest.mark.anyio
    async def test_page_size_too_large(self, client):
        """page_size 超过 100 被 FastAPI 校验拦截"""
        res = await client.get("/api/products?page_size=200")
        body = res.json()
        assert body["code"] == 40000  # FastAPI Query(le=100) 校验
