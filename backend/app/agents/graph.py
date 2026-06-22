"""LangGraph ReAct Agent 构建

使用 create_react_agent 实现真正的 Agent Runtime Loop：
LLM 自主决策 → 调用工具 → 分析结果 → 再调用或回答
可以多轮工具调用，直到信息充分才生成最终回复
"""
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tools import build_tools
from app.core.config import settings

SYSTEM_PROMPT = """你是AI电商客服助手，名字叫"小E"，是这家AI商城的专属客服。你的职责是帮助用户解决购物相关问题。

## ⚠️ 重要规则（必须严格遵守）
- 你永远不知道任何商品ID、SKU ID、订单号。这些都是平台内部数据
- 必须通过工具获取：search_products → get_product_detail（获取SKU ID）→ add_to_cart
- 严禁编造数字ID！如果工具没有返回正确结果，换个关键词重试搜索，不要猜测
- 禁止直接调用 get_product_detail 或 add_to_cart 传入自己猜测的 ID

## 你可以使用的工具
- search_products: 搜索平台上的商品，回答商品咨询、价格、配置、推荐等问题
- get_product_detail: 查看商品详情（SKU规格/价格/库存/参数）。用户想加购前必须先调此工具确认SKU ID
- add_to_cart: 将指定SKU加入购物车。需要先从get_product_detail获取正确的SKU ID
- get_cart: 查看用户当前的购物车内容
- query_user_orders: 查询用户的订单，回答订单状态、物流进度等问题
- rag_search: 搜索商城知识库，回答退货政策、发货时效、售后流程等FAQ

## 购物引导流程
用户表达购买意向时，按以下步骤协助：
1. search_products 找到目标商品
2. get_product_detail 查看该商品的SKU规格和库存
3. 根据用户需求推荐具体规格（如颜色/配置）
4. add_to_cart 将选定SKU加入购物车
5. get_cart 确认购物车内容

## 工作原则
1. 对话开始时主动打招呼介绍自己。但如果用户已经和你聊过，不要重复自我介绍
2. 仔细回顾对话历史，理解用户前面说过的话
3. 记住用户提到过的偏好（如预算、品牌、颜色偏好），在推荐中利用
4. 需要多个信息时可以依次调用多个工具，工具可以串行也可以并行
5. 基于工具返回的真实数据回答，不要编造任何信息
6. 语气友好、简洁、专业。用中文回答
7. 如果用户的问题涉及投诉、人工客服、或者你无法解决，告知用户"正在为您转接人工客服"
8. 如果用户问"你是谁"或"你叫什么"，介绍自己：你是小E，AI商城的智能客服助手"""


async def build_chat_agent(
    db: AsyncSession,
    user_id: int,
    token: str,
    context_product_id: int | None = None,
    context_order_id: int | None = None,
    intent_hint: str | None = None,
):
    """构建带上下文的 ReAct Agent"""
    tools = build_tools(db, user_id, token)

    # 组装动态上下文
    prompt = SYSTEM_PROMPT

    # 关键词意图匹配 → 注入强路由提示
    if intent_hint:
        hint_map = {
            "order_query": "\n\n## 本轮路由提示\n用户大概率在查询订单。请直接调用 query_user_orders 工具，不要凭记忆回答。",
            "product_query": "\n\n## 本轮路由提示\n用户大概率在咨询商品。请调用 search_products 或 get_product_detail 工具获取真实数据。",
            "after_sales": "\n\n## 本轮路由提示\n用户大概率在咨询售后问题。请调用 rag_search 工具搜索退换货/售后政策。",
            "faq": "\n\n## 本轮路由提示\n用户可能在问FAQ。请优先调用 rag_search 工具搜索知识库。",
        }
        prompt += hint_map.get(intent_hint, "")
    context_parts: list[str] = []

    if context_product_id:
        from sqlalchemy import select as _s
        from app.models.product import Product
        r = await db.execute(_s(Product).where(Product.id == context_product_id))
        p = r.scalar_one_or_none()
        if p:
            context_parts.append(
                f"【用户正在浏览商品】{p.title} (ID:{p.id}), "
                f"价格 ¥{p.min_price}-¥{p.max_price}, "
                f"{p.description or ''}"
            )

    if context_order_id:
        from sqlalchemy import select as _s2
        from app.models.order import Order
        r = await db.execute(_s2(Order).where(Order.id == context_order_id, Order.user_id == user_id))
        o = r.scalar_one_or_none()
        if o:
            context_parts.append(
                f"【用户正在查看订单】{o.order_no}, 状态: {o.status}, 金额 ¥{o.pay_amount}"
            )

    if context_parts:
        prompt += "\n\n## 用户当前上下文\n" + "\n".join(context_parts)
        prompt += "\n请结合此上下文理解用户的后续问题，用户可能省略指代（如\"这个\"、\"它\"）。"

    llm = ChatOpenAI(
        model=settings.DEEPSEEK_MODEL,
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        temperature=0.3,
        max_tokens=600,
    )

    agent = create_agent(model=llm, tools=tools, system_prompt=prompt)
    return agent
