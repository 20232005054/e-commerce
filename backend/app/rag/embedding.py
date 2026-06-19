"""DashScope 嵌入模型封装 (text-embedding-v3, 512d)"""
import dashscope

from app.core.config import settings


async def embed_texts(texts: list[str], text_type: str = "query") -> list[list[float]]:
    """
    批量获取文本嵌入向量
    text_type: "query" | "document"
    返回: [[float, ...], ...] 长度与 texts 一致
    """
    dashscope.api_key = settings.DASHSCOPE_API_KEY

    # DashScope 的 call 是同步的，用 run_in_executor 避免阻塞
    import asyncio
    loop = asyncio.get_running_loop()

    def _call():
        results = []
        for text in texts:
            resp = dashscope.TextEmbedding.call(
                model=settings.DASHSCOPE_EMBEDDING_MODEL,
                input=text,
                text_type=text_type,
                dimension=settings.DASHSCOPE_EMBEDDING_DIMENSION,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Embedding failed: {resp.code} {resp.message}")
            results.append(resp.output["embeddings"][0]["embedding"])
        return results

    return await loop.run_in_executor(None, _call)


async def embed_text(text: str, text_type: str = "query") -> list[float]:
    """单条文本嵌入"""
    results = await embed_texts([text], text_type)
    return results[0]
