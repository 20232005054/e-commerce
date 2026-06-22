"""AI 客服路由：会话管理 + Agent Runtime Loop + SSE 流式对话"""
import json

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import AIMessage, HumanMessage

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token
from app.models.chat import AgentExecutionLog, ChatMessage, ChatSession
from app.models.user import User
from app.schemas.common import APIResponse
from app.agents.graph import SYSTEM_PROMPT, build_chat_agent

router = APIRouter(prefix="/api/chat", tags=["AI客服"])


# ====== Session CRUD ======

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
    msgs = await db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id))
    for m in msgs.scalars().all():
        await db.delete(m)
    logs = await db.execute(select(AgentExecutionLog).where(AgentExecutionLog.session_id == session_id))
    for l in logs.scalars().all():
        await db.delete(l)
    await db.delete(session)
    await db.flush()
    return APIResponse(message="已删除")


# ====== 转人工 ======

@router.post("/sessions/{session_id}/transfer")
async def transfer_session(
    session_id: str,
    reason: str = Query(""),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """用户请求转人工"""
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id,
                                   ChatSession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        return APIResponse(code=40400, message="会话不存在")
    if session.status == "transferred":
        return APIResponse(code=40900, message="已转人工，请等待处理")

    session.status = "transferred"
    db.add(session)

    # 写一条系统消息记录转人工原因
    system_msg = ChatMessage(
        session_id=session_id, role="system",
        content=reason or "用户请求转接人工客服",
    )
    db.add(system_msg)
    await db.flush()
    await db.commit()

    return APIResponse(message="已转接人工客服，请描述您的问题，我们会尽快处理")


# ====== 强制预调工具 ======

async def _force_call_tool(intent: str, db: AsyncSession, user_id: int, token: str, keyword: str) -> str | None:
    """根据意图直接调 API，keyword 是 LLM 提取的纯净搜索词"""
    import httpx as _httpx
    try:
        if intent == "order_query":
            async with _httpx.AsyncClient() as c:
                r = await c.get(f"http://localhost:8000/api/orders",
                    params={"page_size": 10},
                    headers={"Authorization": f"Bearer {token}"})
                if r.status_code == 200:
                    items = r.json()["data"]["items"]
                    if not items:
                        return None  # 确实无订单，不告诉Agent
                    lines = ["【系统预查询：你的订单】"]
                    for o in items:
                        lines.append(f"- 订单号:{o['order_no']} 状态:{o['status']} 金额:¥{o['pay_amount']} 收件人:{o['receiver_name']}")
                    return "\n".join(lines)

        elif intent == "product_query":
            # keyword 已是 LLM 提取的纯净搜索词（如 iPhone 16 Pro Max）
            async with _httpx.AsyncClient() as c:
                r = await c.get(f"http://localhost:8000/api/products",
                    params={"keyword": keyword, "page_size": 5})
                if r.status_code == 200:
                    items = r.json()["data"]["items"]
                    if not items:
                        # 放宽：只用前几个词
                        words = keyword.split()[:3]
                        r = await c.get(f"http://localhost:8000/api/products",
                            params={"keyword": " ".join(words), "page_size": 5})
                        if r.status_code == 200:
                            items = r.json()["data"]["items"]
                    if not items:
                        return None
                    lines = ["【系统预查询：商品搜索结果，请基于以下数据回答，只回答商品相关问题。】"]
                    for p in items:
                        lines.append(f"- ID:{p['id']} {p['title']} ¥{p['min_price']}-¥{p['max_price']} 售{p['sales_count']}")
                    return "\n".join(lines)

        elif intent == "faq":
            from app.rag.retriever import hybrid_search
            results = await hybrid_search(db, keyword, top_k=3)
            if results:
                return "【系统预查询：知识库】\n" + "\n".join(
                    f"- {r['content'][:300]}" for r in results
                )
    except Exception as e:
        print(f"[Agent] 预查询失败: {e}")
    return None


# ====== Agent Runtime Loop (SSE) ======

@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: str,
    content: str = Query(...),
    context_product_id: int | None = Query(None),
    context_order_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """发送消息，Agent Runtime Loop + SSE 流式返回"""
    # 验证会话 + 更新上下文
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id,
                                   ChatSession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        return APIResponse(code=40400, message="会话不存在")

    if context_product_id:
        session.context_product_id = context_product_id
    if context_order_id:
        session.context_order_id = context_order_id
    db.add(session)
    await db.flush()

    # 保存用户消息
    user_msg = ChatMessage(session_id=session_id, role="user", content=content)
    db.add(user_msg)
    await db.flush()

    # 查询历史消息（近 20 条），构建多轮对话上下文
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(20)
    )
    history = list(history_result.scalars().all())
    history.reverse()  # 按时间正序

    history_messages = []
    for m in history:
        if m.role == "user":
            history_messages.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            # 过滤有毒假回复（tools=[] 的 assistant 消息）
            if m.agent_name == "faq_agent" and "查" in (m.content or ""):
                continue  # 跳过编造的假查询结果
            history_messages.append(AIMessage(content=m.content))

    # 内部 Token（Agent 调 API 用）
    internal_token = create_access_token(user.id)

    # === 意图分类 + 关键词提取 + 强制预调工具 ===
    # LLM 一次性输出: intent | keyword
    # 如: "product_query | iPhone 16 Pro Max" → keyword 直接用于搜索
    pre_fetch_result: str | None = None
    try:
        from app.core.llm import chat_complete
        cls_result = await chat_complete(
            messages=[{"role": "user", "content": f"""分析用户意图并提取搜索关键词。
回复格式: INTENT | KEYWORD
INTENT 可选: order_query / product_query / faq / none
KEYWORD: product_query提取商品名/品牌/型号(如iPhone 16 Pro Max)，faq提取问题主题(如退货)，order_query填-。
示例:
"帮我查订单" → order_query | -
"iPhone 16 Pro Max 多少钱" → product_query | iPhone 16 Pro Max
"如何退货" → faq | 退货
用户消息: {content}"""}],
            max_tokens=30,
        )
        parts = cls_result["content"].strip().split("|", 1)
        tag = parts[0].strip() if parts else ""
        keyword = parts[1].strip() if len(parts) > 1 else content
        if tag in ("order_query", "product_query", "faq"):
            pre_fetch_result = await _force_call_tool(tag, db, user.id, internal_token, keyword)
            if pre_fetch_result:
                print(f"[Agent] 预查询: {tag} keyword={keyword[:40]} → {len(pre_fetch_result)} 字")
    except Exception:
        pass  # LLM 挂了也不影响

    # 构建 Agent
    agent = await build_chat_agent(
        db, user.id, internal_token,
        context_product_id=context_product_id,
        context_order_id=context_order_id,
    )

    # 收集流式结果
    full_response: list[str] = []
    tools_used: list[str] = []
    intent = "faq"

    async def event_stream():
        nonlocal intent, full_response, tools_used

        # 【日志】Agent 输入一览
        print(f"\n{'='*60}")
        print(f"[Agent] Session: {session_id}")
        print(f"[Agent] SystemPrompt 首200字: ...{SYSTEM_PROMPT[-200:]}")
        print(f"[Agent] 上下文注入: product_id={context_product_id}, order_id={context_order_id}")
        print(f"[Agent] 历史消息数: {len(history_messages)}")
        for i, m in enumerate(history_messages[-4:]):  # 只看最后4条
            role = "USER" if isinstance(m, HumanMessage) else "AI"
            print(f"[Agent] 历史[{i}] {role}: {m.content[:80]}")
        print(f"{'='*60}")

        # 思考中
        yield f"event: thinking\ndata: {json.dumps({'stage': 'thinking', 'message': 'AI 正在思考...'})}\n\n"

        # 拼接预查询结果到 Agent 上下文
        agent_messages = [*history_messages]
        if pre_fetch_result:
            agent_messages.append(AIMessage(content=pre_fetch_result))

        try:
            async for event in agent.astream_events(
                {"messages": agent_messages},
                version="v2",
            ):
                kind = event["event"]

                # ---- Tool Call Start ----
                if kind == "on_tool_start":
                    tool_name = event.get("name", "")
                    tools_used.append(tool_name)
                    tool_input = event.get("data", {}).get("input", {})
                    print(f"[Agent] 🔧 调用工具: {tool_name} → 参数: {json.dumps(tool_input, ensure_ascii=False)[:200]}")

                    if tool_name == "rag_search":
                        intent = "faq"
                        yield f"event: retrieving\ndata: {json.dumps({'stage': 'rag', 'tool': 'rag_search', 'message': '正在搜索知识库...'})}\n\n"
                    elif tool_name == "search_products":
                        intent = "product_query"
                        yield f"event: retrieving\ndata: {json.dumps({'stage': 'tool', 'tool': 'search_products', 'message': '正在搜索商品...'})}\n\n"
                    elif tool_name == "query_user_orders":
                        intent = "order_query"
                        yield f"event: retrieving\ndata: {json.dumps({'stage': 'tool', 'tool': 'query_user_orders', 'message': '正在查询订单...'})}\n\n"
                    else:
                        yield f"event: retrieving\ndata: {json.dumps({'stage': 'tool', 'tool': tool_name})}\n\n"

                # ---- LLM Token Stream ----
                elif kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if hasattr(chunk, "content") and chunk.content:
                        token = chunk.content
                        if isinstance(token, str):
                            full_response.append(token)
                            yield f"event: message\ndata: {json.dumps({'token': token})}\n\n"

                # ---- Tool End ----
                elif kind == "on_tool_end":
                    tool_output = event.get("data", {}).get("output", "")
                    print(f"[Agent] ✅ 工具完成: {tool_name} → 返回: {str(tool_output)[:200]}")

        except Exception as e:
            full_response.append(f"[处理出错: {str(e)}]")

        response_text = "".join(full_response)
        agent_name = {
            "search_products": "product_agent",
            "query_user_orders": "order_agent",
            "rag_search": "faq_agent",
        }.get(tools_used[0] if tools_used else "", "faq_agent")

        # 【日志】Agent 输出摘要
        print(f"[Agent] 🎯 最终回复 ({len(response_text)} 字): {response_text[:200]}")
        print(f"[Agent] 📊 本轮: intent={intent}, agent={agent_name}, tools={tools_used}")
        print(f"{'='*60}\n")

        # 持久化执行日志到 agent_execution_logs 表
        exec_log = AgentExecutionLog(
            session_id=session_id,
            agent_name=agent_name,
            node_name="react_agent",
            input_state={"messages": [m.content[:100] for m in history_messages[-3:]]},
            output_state={"response": response_text[:500], "intent": intent},
            tool_calls=[{"name": t} for t in tools_used],
            latency_ms=None,
        )
        db.add(exec_log)

        assistant_msg = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=response_text,
            agent_name=agent_name,
            intent=intent,
            retrieved_chunks=[],
        )
        db.add(assistant_msg)
        session.message_count = (session.message_count or 0) + 2
        session.title = content[:50]
        db.add(session)
        await db.flush()
        await db.commit()

        yield f"event: done\ndata: {json.dumps({'message_id': assistant_msg.id, 'agent': agent_name, 'intent': intent, 'tools': tools_used})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
