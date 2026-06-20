"""Agent Tools — 注册给 LangGraph ReAct Agent 的工具集

每个 tool 是带 docstring 的 async 函数，LangChain 自动推导 schema 给 LLM。
需要注入的上下文（db, user_id, token）通过闭包捕获。
"""
import json

import httpx
from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.retriever import hybrid_search

API_BASE = "http://localhost:8000/api"


def build_tools(db: AsyncSession, user_id: int, token: str) -> list:
    """创建带有当前请求上下文的工具集"""

    @tool
    async def search_products(keyword: str) -> str:
        """搜索电商平台上的商品。输入关键词（如"手机"、"iPhone"），返回匹配的商品列表（JSON）。用于回答商品咨询、价格查询、库存情况等问题。"""
        async with httpx.AsyncClient() as c:
            r = await c.get(f"{API_BASE}/products", params={"keyword": keyword, "page_size": 5})
            if r.status_code == 200:
                items = r.json()["data"]["items"]
                if not items:
                    return "未找到匹配的商品"
                result = []
                for p in items:
                    result.append({
                        "id": p["id"], "title": p["title"],
                        "price": f"¥{p['min_price']}-¥{p['max_price']}",
                        "sales": p.get("sales_count", 0),
                        "rating": p.get("avg_rating", 0),
                    })
                return json.dumps(result, ensure_ascii=False)
            return "商品搜索失败"

    @tool
    async def query_user_orders(status: str = "") -> str:
        """查询当前用户的订单。可指定状态过滤：pending_pay(待付款), paid(已付款), shipped(已发货), received(已收货)。返回订单列表（JSON）。"""
        async with httpx.AsyncClient() as c:
            params = {"page_size": 10}
            if status:
                params["status"] = status
            r = await c.get(
                f"{API_BASE}/orders",
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
            if r.status_code == 200:
                items = r.json()["data"]["items"]
                if not items:
                    return "暂无订单记录"
                result = []
                for o in items:
                    result.append({
                        "id": o["id"], "order_no": o["order_no"],
                        "status": o["status"],
                        "amount": f"¥{o['pay_amount']}",
                        "time": o.get("created_at", ""),
                    })
                return json.dumps(result, ensure_ascii=False)
            return "订单查询失败"

    @tool
    async def rag_search(query: str) -> str:
        """搜索电商知识库。用于回答退换货政策、发货时效、售后流程等FAQ类问题。输入自然语言问题，返回相关知识条目（JSON）。"""
        results = await hybrid_search(db, query, top_k=3)
        if not results:
            return "知识库中暂无相关信息"
        return json.dumps(
            [{"score": r["score"], "content": r["content"]} for r in results],
            ensure_ascii=False,
        )

    return [search_products, query_user_orders, rag_search]
