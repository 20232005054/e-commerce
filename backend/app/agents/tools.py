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

    @tool
    async def get_product_detail(product_id: int) -> str:
        """查看商品详情。输入商品ID，返回商品的完整信息：标题、副标题、价格区间、所有SKU规格（名称+价格+库存）、属性参数。用户需要加购前必须先调用此工具确认SKU。"""
        async with httpx.AsyncClient() as c:
            r = await c.get(f"{API_BASE}/products/{product_id}")
            if r.status_code != 200:
                return "商品不存在"
            d = r.json()
            if d["code"] != 0:
                return f"查询失败: {d.get('message', '未知错误')}"
            p = d["data"]
            lines = [
                f"【{p['title']}】",
                f"副标题: {p.get('subtitle', '') or '无'}",
                f"价格: ¥{p['min_price']}-¥{p['max_price']}",
                f"销量: {p.get('sales_count', 0)} 评分: {p.get('avg_rating', 0)}",
                "",
                "▼ 可选规格(SKU):",
            ]
            for s in p.get("skus", []):
                lines.append(
                    f"  SKU ID={s['id']} | {s.get('spec_desc', '默认')} | "
                    f"¥{s['price']} | 库存:{s.get('stock', 0)}件"
                )
            if p.get("attrs"):
                lines.append("")
                lines.append("▼ 属性参数:")
                for a in p["attrs"]:
                    lines.append(f"  {a['attr_name']}: {a['attr_value']}")
            return "\n".join(lines)

    @tool
    async def add_to_cart(sku_id: int, quantity: int = 1) -> str:
        """将商品加入购物车。sku_id参数必须从get_product_detail返回的SKU列表中选择，quantity默认为1。"""
        async with httpx.AsyncClient() as c:
            r = await c.post(
                f"{API_BASE}/cart/items",
                json={"sku_id": sku_id, "quantity": quantity},
                headers={"Authorization": f"Bearer {token}"},
            )
            d = r.json()
            if d["code"] == 0:
                return f"已成功加入购物车 (SKU ID={sku_id}, 数量={quantity})"
            return f"加入购物车失败: {d.get('message', '未知错误')}"

    @tool
    async def get_cart() -> str:
        """查看当前用户的购物车内容，包括每件商品的标题、规格、价格、数量和勾选状态。"""
        async with httpx.AsyncClient() as c:
            r = await c.get(
                f"{API_BASE}/cart",
                headers={"Authorization": f"Bearer {token}"},
            )
            d = r.json()
            if d["code"] != 0:
                return f"获取购物车失败: {d.get('message', '未知错误')}"
            items = d["data"].get("items", [])
            if not items:
                return "购物车当前为空"
            lines = [f"购物车 (共{d['data']['total_count']}件, 已选合计¥{d['data']['selected_amount']:.2f}):"]
            for i in items:
                sel = "✓" if i["is_selected"] else "○"
                lines.append(
                    f"  {sel} {i['product_title']} | {i.get('sku_spec', '默认')} | "
                    f"¥{i['price']} × {i['quantity']} | 库存:{i.get('stock', '?')}件"
                )
            return "\n".join(lines)

    return [search_products, query_user_orders, rag_search, get_product_detail, add_to_cart, get_cart]
