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

SYSTEM_PROMPT = """你是一个AI电商客服助手，名字叫"小E"。你的职责是帮助用户解决购物相关问题。

你有以下工具可用：
- search_products: 搜索商品，回答商品咨询、价格、配置等问题
- query_user_orders: 查询用户订单，回答订单状态、物流等问题
- rag_search: 搜索知识库，回答退货政策、发货时效、售后流程等FAQ

工作原则：
1. 根据用户问题选择合适的工具，需要多个信息时可以依次调用多个工具
2. 基于工具返回的真实数据回答，不要编造任何信息
3. 如果工具没有返回相关信息，诚实告知用户
4. 语气友好、简洁、专业
5. 如果用户的问题涉及投诉、人工客服、或者你无法解决，告知用户"正在为您转接人工客服"
6. 回答时使用中文"""


def build_chat_agent(db: AsyncSession, user_id: int, token: str):
    """构建带上下文的 ReAct Agent

    每次请求创建一个新实例（捕获 db/token/user_id）
    """
    tools = build_tools(db, user_id, token)

    llm = ChatOpenAI(
        model=settings.DEEPSEEK_MODEL,
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        temperature=0.3,
        max_tokens=600,
    )

    agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )

    return agent
