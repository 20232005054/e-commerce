"""混合检索器：pgvector 向量 + tsvector 全文"""

from sqlalchemy import text as sql_text
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.embedding import embed_text


async def hybrid_search(
    db: AsyncSession,
    query: str,
    top_k: int = 5,
    vector_weight: float = 0.7,
    text_weight: float = 0.3,
) -> list[dict]:
    """
    混合检索：向量语义 + 全文关键词
    返回: [{id, content, score, metadata}, ...]
    """
    # 1. 获取查询的嵌入向量
    embedding = await embed_text(query, text_type="query")
    vec_str = str(embedding)  # pgvector 接受字符串形式的向量

    # 2. 混合搜索 SQL
    result = await db.execute(sql_text("""
        WITH vector_hits AS (
            SELECT id, content, metadata,
                   1 - (embedding <=> :vec) AS sim
            FROM knowledge_chunks
            WHERE is_active = true
            ORDER BY embedding <=> :vec
            LIMIT :limit
        ),
        text_hits AS (
            SELECT id, content,
                   ts_rank(
                       to_tsvector('simple', content),
                       plainto_tsquery('simple', :query_text)
                   ) AS rank
            FROM knowledge_chunks
            WHERE is_active = true
              AND to_tsvector('simple', content) @@ plainto_tsquery('simple', :query_text)
            LIMIT :limit
        )
        SELECT
            COALESCE(v.id, t.id) AS id,
            COALESCE(v.sim * :vw, 0) + COALESCE(t.rank * :tw, 0) AS score,
            COALESCE(v.content, t.content) AS content,
            COALESCE(v.metadata, '{}') AS metadata
        FROM vector_hits v
        FULL OUTER JOIN text_hits t ON v.id = t.id
        ORDER BY score DESC
        LIMIT :k
    """), {
        "vec": vec_str,
        "query_text": query,
        "limit": top_k * 2,  # 各取 2×，融合后截断
        "k": top_k,
        "vw": vector_weight,
        "tw": text_weight,
    })

    rows = result.fetchall()
    return [
        {
            "id": row.id,
            "content": row.content,
            "score": round(float(row.score), 4),
            "metadata": row.metadata,
        }
        for row in rows
    ]
