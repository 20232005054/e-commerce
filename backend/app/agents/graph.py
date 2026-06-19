"""LangGraph Agent 编排：Router → Agent → Synthesizer"""
from langgraph.graph import StateGraph, END

from app.agents.intent_patterns import quick_match
from app.agents.state import ChatState
from app.agents.tools import (
    get_order_detail, get_product_detail, query_user_orders, search_products,
)
from app.core.llm import chat_complete
from app.rag.retriever import hybrid_search


# ---- Router Node ----
async def router_node(state: ChatState, db) -> dict:
    """意图路由：关键词快速匹配 → LLM 兜底"""
    last_msg = state["messages"][-1]["content"] if state["messages"] else ""

    # 1. 关键词快速匹配
    intent, confidence = quick_match(last_msg)
    if intent and confidence >= 0.5:
        return {"intent": intent, "intent_confidence": confidence}

    # 2. LLM 兜底
    prompt = f"""你是电商客服路由。分析用户问题，返回 JSON。

用户问题: {last_msg}

返回格式: {{"intent":"...", "confidence":0.x}}
intent 可选: product_query | order_query | after_sales | faq"""
    result = await chat_complete(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100,
    )
    content = result["content"]
    # 简单解析 JSON
    import json
    try:
        data = json.loads(content.strip().removeprefix("```json").removesuffix("```").strip())
        return {"intent": data.get("intent", "faq"), "intent_confidence": data.get("confidence", 0.5)}
    except Exception:
        return {"intent": "faq", "intent_confidence": 0.5}


# ---- Agent Node ----
async def agent_node(state: ChatState, db, token: str = "") -> dict:
    """根据意图执行工具调用"""
    intent = state.get("intent", "faq")
    tool_results = {}
    agent_name = "faq_agent"
    user_id = state.get("user_id", 0)
    last_msg = state["messages"][-1]["content"] if state["messages"] else ""

    if intent == "product_query":
        agent_name = "product_agent"
        products = await search_products(last_msg)
        tool_results["products"] = products

    elif intent == "order_query":
        agent_name = "order_agent"
        if token and user_id:
            orders = await query_user_orders(user_id, token)
            tool_results["orders"] = orders

    elif intent == "after_sales":
        agent_name = "after_sales_agent"

    # 所有 intent 都做 RAG 检索
    retrieved = await hybrid_search(db, last_msg, top_k=3)

    return {
        "tool_results": tool_results,
        "retrieved_docs": retrieved,
        "agent_name": agent_name,
    }


# ---- Synthesizer Node ----
async def synthesizer_node(state: ChatState) -> dict:
    """LLM 综合工具结果 + RAG 检索 + 对话历史 → 生成回复"""
    intent = state.get("intent", "faq")
    tools = state.get("tool_results", {})
    docs = state.get("retrieved_docs", [])

    # 构建 prompt
    context_parts = []

    if docs:
        context_parts.append("【知识库参考】")
        for d in docs[:3]:
            context_parts.append(f"- {d['content']}")

    if tools.get("products"):
        context_parts.append("\n【商品查询结果】")
        for p in tools["products"][:5]:
            context_parts.append(
                f"- {p['title']}, 价格: ¥{p['min_price']}-¥{p['max_price']}, 销量: {p['sales_count']}"
            )

    if tools.get("orders"):
        context_parts.append("\n【订单查询结果】")
        for o in tools["orders"][:5]:
            context_parts.append(
                f"- 订单号: {o['order_no']}, 状态: {o['status']}, 金额: ¥{o['pay_amount']}"
            )

    context = "\n".join(context_parts) if context_parts else "无额外上下文"

    user_msg = state["messages"][-1]["content"]

    prompt = f"""你是 AI 电商客服助手。请根据上下文回答用户问题。

上下文:
{context}

用户问题: {user_msg}

要求:
- 基于上下文回答，不要编造信息
- 语气友好、简洁
- 如果上下文中没有相关信息，诚实告知
- 如果是订单查询，告知订单状态
- 如果是商品咨询，给出关键信息"""

    result = await chat_complete(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500,
    )

    return {"final_response": result["content"]}


# ---- 构建 Graph ----
def build_chat_graph():
    graph = StateGraph(ChatState)

    graph.add_node("router", router_node)
    graph.add_node("agent", agent_node)
    graph.add_node("synthesizer", synthesizer_node)

    graph.set_entry_point("router")
    graph.add_edge("router", "agent")
    graph.add_edge("agent", "synthesizer")
    graph.add_edge("synthesizer", END)

    return graph.compile()
