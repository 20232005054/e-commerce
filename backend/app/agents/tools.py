"""Agent 工具：调自己的 API 获取上下文"""
import httpx

API_BASE = "http://localhost:8000/api"


async def search_products(keyword: str, limit: int = 5) -> list[dict]:
    """搜索商品"""
    async with httpx.AsyncClient() as c:
        r = await c.get(f"{API_BASE}/products", params={"keyword": keyword, "page_size": limit})
        if r.status_code == 200:
            return r.json()["data"]["items"]
        return []


async def get_product_detail(product_id: int) -> dict | None:
    """获取商品详情"""
    async with httpx.AsyncClient() as c:
        r = await c.get(f"{API_BASE}/products/{product_id}")
        if r.status_code == 200 and r.json()["code"] == 0:
            return r.json()["data"]
        return None


async def query_user_orders(user_id: int, token: str, status: str = "") -> list[dict]:
    """查询用户订单"""
    async with httpx.AsyncClient() as c:
        r = await c.get(
            f"{API_BASE}/orders",
            params={"status": status, "page_size": 10},
            headers={"Authorization": f"Bearer {token}"},
        )
        if r.status_code == 200:
            return r.json()["data"]["items"]
        return []


async def get_order_detail(order_id: int, token: str) -> dict | None:
    """获取订单详情"""
    async with httpx.AsyncClient() as c:
        r = await c.get(
            f"{API_BASE}/orders/{order_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        if r.status_code == 200 and r.json()["code"] == 0:
            return r.json()["data"]
        return None
