"""LangGraph ChatState 定义"""
from typing import TypedDict


class ChatState(TypedDict):
    messages: list[dict]          # 对话历史 [{role, content}, ...]
    user_id: int                  # 当前用户 ID
    intent: str                   # 识别的意图
    intent_confidence: float      # 意图置信度
    retrieved_docs: list[dict]    # RAG 检索结果
    tool_results: dict            # 工具调用结果
    final_response: str           # 最终回复
    agent_name: str               # 处理 Agent 名
