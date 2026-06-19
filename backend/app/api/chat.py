"""AI 客服路由：会话管理 + SSE 流式对话"""
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import build_chat_graph
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.common import APIResponse

router = APIRouter(prefix="/api/chat", tags=["AI客服"])


# ---- Session ----
@router.post("/sessions")
async def create_session(
    context_product_id: int = Query(None),
    context_order_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    session = ChatSession(
        user_id=user.id,
        context_product_id=context_product_id,
        context_order_id=context_order_id,
        title="新对话",
    )
    db.add(session)
    await db.flush()
    return APIResponse(data={"session_id": str(session.id), "title": session.title})


@router.get("/sessions")
async def list_sessions(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.user_id == user.id)
        .order_by(ChatSession.updated_at.desc())
    )
    sessions = result.scalars().all()
    return APIResponse(data=[{
        "id": str(s.id), "title": s.title, "status": s.status,
        "message_count": s.message_count,
        "created_at": str(s.created_at),
    } for s in sessions])


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id,
                                   ChatSession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        return APIResponse(code=40400, message="会话不存在")

    msgs_result = await db.execute(
        select(ChatMessage).where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
    )
    messages = msgs_result.scalars().all()

    return APIResponse(data={
        "id": str(session.id), "title": session.title, "status": session.status,
        "messages": [{
            "id": m.id, "role": m.role, "content": m.content,
            "agent_name": m.agent_name, "intent": m.intent,
            "created_at": str(m.created_at),
        } for m in messages],
    })


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id,
                                   ChatSession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        return APIResponse(code=40400, message="会话不存在")
    # 删除关联消息
    msgs = await db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id))
    for m in msgs.scalars().all():
        await db.delete(m)
    await db.delete(session)
    await db.flush()
    return APIResponse(message="已删除")


# ---- SSE Message ----
@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: str,
    content: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """发送消息，SSE 流式返回"""
    # 验证会话
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id,
                                   ChatSession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        return APIResponse(code=40400, message="会话不存在")

    # 保存用户消息
    user_msg = ChatMessage(session_id=session_id, role="user", content=content)
    db.add(user_msg)
    await db.flush()

    # 从 token 提取（从依赖注入不好拿，这里用 get_current_user 返回的 user 信息）
    # 重构 token 为内部使用
    from app.core.security import create_access_token
    internal_token = create_access_token(user.id)

    # 构建 state
    state = {
        "messages": [{"role": "user", "content": content}],
        "user_id": user.id,
        "intent": "faq",
        "intent_confidence": 0.0,
        "retrieved_docs": [],
        "tool_results": {},
        "final_response": "",
        "agent_name": "router",
    }

    # 编译 Graph（每次请求实例化，方便传 db）
    graph = build_chat_graph()

    async def event_stream():
        # Phase 1: Router
        yield f"event: thinking\ndata: {json.dumps({'stage': 'intent', 'message': '正在分析问题...'})}\n\n"

        router_result = await router_node_standalone(state, db)
        state.update(router_result)

        yield f"event: thinking\ndata: {json.dumps({'stage': 'intent', 'intent': state['intent'], 'agent': state.get('agent_name', '')})}\n\n"

        # Phase 2: Agent + RAG
        yield f"event: retrieving\ndata: {json.dumps({'stage': 'rag', 'message': '正在检索知识库...'})}\n\n"

        agent_result = await agent_node_standalone(state, db, internal_token)
        state.update(agent_result)

        # Phase 3: Synthesizer (流式)
        yield f"event: message\ndata: {json.dumps({'stage': 'reply', 'message': '正在生成回复...'})}\n\n"

        final = await synthesizer_node_standalone(state)
        state.update(final)

        full_response = state["final_response"]
        # 模拟流式输出
        for i in range(0, len(full_response), 3):
            chunk = full_response[i:i+3]
            yield f"event: message\ndata: {json.dumps({'token': chunk})}\n\n"

        # Phase 4: Done
        assistant_msg = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=full_response,
            agent_name=state.get("agent_name", "faq_agent"),
            intent=state.get("intent", "faq"),
            retrieved_chunks=state.get("retrieved_docs", []),
        )
        db.add(assistant_msg)
        session.message_count = (session.message_count or 0) + 2  # user + assistant
        session.title = content[:50]  # 用第一条消息做标题
        db.add(session)
        await db.flush()
        await db.commit()

        yield f"event: done\ndata: {json.dumps({'message_id': assistant_msg.id, 'agent': state.get('agent_name', 'faq_agent'), 'intent': state.get('intent', 'faq')})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---- 独立的节点函数（方便传 db 和 token）----
async def router_node_standalone(state: dict, db) -> dict:
    from app.agents.intent_patterns import quick_match
    last_msg = state["messages"][-1]["content"] if state["messages"] else ""

    intent, confidence = quick_match(last_msg)
    if intent and confidence >= 0.5:
        return {"intent": intent, "intent_confidence": confidence}

    from app.core.llm import chat_complete
    prompt = f"""你是电商客服路由。分析用户问题，返回 JSON。
用户问题: {last_msg}
返回格式: {{"intent":"...", "confidence":0.x}}
intent 可选: product_query | order_query | after_sales | faq"""
    result = await chat_complete(messages=[{"role": "user", "content": prompt}], max_tokens=100)
    try:
        import json as _j
        c = result["content"].strip().removeprefix("```json").removesuffix("```").strip()
        d = _j.loads(c)
        return {"intent": d.get("intent", "faq"), "intent_confidence": d.get("confidence", 0.5)}
    except Exception:
        return {"intent": "faq", "intent_confidence": 0.5}


async def agent_node_standalone(state: dict, db, token: str) -> dict:
    intent = state.get("intent", "faq")
    agent_name = "faq_agent"
    tools = {}
    user_id = state.get("user_id", 0)
    last_msg = state["messages"][-1]["content"] if state["messages"] else ""

    if intent == "product_query":
        agent_name = "product_agent"
        from app.agents.tools import search_products
        products = await search_products(last_msg)
        tools["products"] = products

    elif intent == "order_query":
        agent_name = "order_agent"
        from app.agents.tools import query_user_orders
        orders = await query_user_orders(user_id, token)
        tools["orders"] = orders

    elif intent == "after_sales":
        agent_name = "after_sales_agent"

    from app.rag.retriever import hybrid_search
    retrieved = await hybrid_search(db, last_msg, top_k=3)

    return {"tool_results": tools, "retrieved_docs": retrieved, "agent_name": agent_name}


async def synthesizer_node_standalone(state: dict) -> dict:
    from app.core.llm import chat_complete
    tools = state.get("tool_results", {})
    docs = state.get("retrieved_docs", [])
    parts = []

    if docs:
        parts.append("【知识库参考】")
        for d in docs[:3]:
            parts.append(f"- {d['content']}")

    if tools.get("products"):
        parts.append("\n【商品查询结果】")
        for p in tools["products"][:5]:
            parts.append(f"- {p['title']}, ¥{p['min_price']}-¥{p['max_price']}")

    if tools.get("orders"):
        parts.append("\n【订单查询结果】")
        for o in tools["orders"][:5]:
            parts.append(f"- {o['order_no']}, 状态:{o['status']}, ¥{o['pay_amount']}")

    context = "\n".join(parts) if parts else "无额外上下文"
    user_msg = state["messages"][-1]["content"]

    prompt = f"""你是 AI 电商客服助手。根据上下文回答用户问题。

上下文:
{context}

用户问题: {user_msg}

要求: 基于上下文回答，不要编造信息。语气友好、简洁。如果上下文中没有相关信息，诚实告知。"""
    result = await chat_complete(messages=[{"role": "user", "content": prompt}], max_tokens=500)
    return {"final_response": result["content"]}
