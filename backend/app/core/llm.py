"""DeepSeek LLM 统一客户端（供 Agent 和 Router 使用）"""
from openai import OpenAI

from app.core.config import settings

_client: OpenAI | None = None


def get_llm() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )
    return _client


async def chat_complete(
    messages: list[dict],
    model: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 1024,
    stream: bool = False,
) -> dict | object:
    """
    调用 DeepSeek V4 Flash
    非流式 → 返回完整响应 dict: {content, tokens, model}
    流式 → 返回 stream 对象
    """
    client = get_llm()
    model = model or settings.DEEPSEEK_MODEL

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=stream,
        extra_body={"thinking": {"type": "disabled"}},  # V4 Flash 关闭思考模式
    )

    if stream:
        return response  # caller 自行迭代

    choice = response.choices[0]
    return {
        "content": choice.message.content,
        "tokens": response.usage.total_tokens if response.usage else 0,
        "model": response.model,
    }
