"""文本分块器（固定大小 + 重叠）"""


def chunk_text(content: str, chunk_size: int = 500, overlap: int = 120) -> list[str]:
    """
    将长文本分成多个块，带重叠区域
    粗略估算：1 中文字符 ≈ 1.5 tokens，所以 500 字符 ≈ 750 tokens
    控制 chunk_size 保证在 512~1024 tokens 范围内
    """
    if len(content) <= chunk_size:
        return [content]

    chunks = []
    start = 0
    while start < len(content):
        end = start + chunk_size
        chunk = content[start:end]

        chunks.append(chunk)
        start = end - overlap

        # 防止死循环（最后一段不够 overlap 时直接结束）
        if start >= len(content):
            break

    return chunks
