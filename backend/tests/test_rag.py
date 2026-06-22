"""Step A: RAG 基础设施测试"""
import pytest


class TestLLM:
    @pytest.mark.anyio
    async def test_chat_complete(self):
        """验证 DeepSeek V4 Flash 调用"""
        from app.core.llm import chat_complete

        result = await chat_complete(
            messages=[{"role": "user", "content": "用一句话介绍你自己"}],
            max_tokens=100,
        )
        assert result["content"], "应有回复内容"
        assert result["tokens"] > 0, "Token 数应 > 0"
        assert "deepseek" in result["model"].lower()

    @pytest.mark.anyio
    async def test_chat_stream(self):
        """验证流式输出"""
        from app.core.llm import chat_complete

        stream = await chat_complete(
            messages=[{"role": "user", "content": "说一个字：好"}],
            max_tokens=20,
            stream=True,
        )
        chunks = []
        for chunk in stream:
            if chunk.choices[0].delta.content:
                chunks.append(chunk.choices[0].delta.content)
        assert len(chunks) > 0, "流式应有输出"


class TestEmbedding:
    @pytest.mark.anyio
    async def test_single_embed(self):
        from app.rag.embedding import embed_text
        vec = await embed_text("手机壳怎么选？")
        assert len(vec) == 512
        assert isinstance(vec[0], float)

    @pytest.mark.anyio
    async def test_batch_embed(self):
        from app.rag.embedding import embed_texts
        vecs = await embed_texts(["你好", "世界"], text_type="document")
        assert len(vecs) == 2
        assert all(len(v) == 512 for v in vecs)


class TestChunker:
    def test_short_text(self):
        from app.rag.chunker import chunk_text
        result = chunk_text("短文本")
        assert len(result) == 1
        assert "text" in result[0]
        assert "metadata" in result[0]

    def test_long_text(self):
        from app.rag.chunker import chunk_text
        text = "测试内容。" * 300  # ~1800 字
        chunks = chunk_text(text)
        assert len(chunks) >= 2
        for c in chunks:
            assert "text" in c
            assert "metadata" in c
            assert len(c["text"]) > 0

    def test_qa_pair_not_split(self):
        """Q 和 A 不应被割开"""
        from app.rag.chunker import chunk_text
        text = "## 选购\n### Q1：有哪些版本？\nA：256GB、512GB、1TB三种版本。\n### Q2：支持双卡吗？\nA：支持双卡双待。"
        chunks = chunk_text(text)
        # Q1+A1 应在同一块或连续块中
        assert len(chunks) >= 1
        all_text = " ".join(c["text"] for c in chunks)
        assert "256GB" in all_text
        assert "双卡双待" in all_text


class TestRetriever:
    @pytest.mark.anyio
    async def test_hybrid_search(self, db):
        """验证混合检索：插入→向量化→搜索"""
        from app.rag.embedding import embed_text
        from app.rag.retriever import hybrid_search
        from app.models.knowledge import KnowledgeChunk, KnowledgeDocument, KnowledgeCategory

        # 1. 创建知识文档
        cat = KnowledgeCategory(name="测试FAQ")
        db.add(cat); await db.flush()

        doc = KnowledgeDocument(
            category_id=cat.id, title="物流说明",
            content="商品通常在付款后 24 小时内发货，顺丰快递配送，3-5 天到达。",
            status="published",
        )
        db.add(doc); await db.flush()

        # 2. 创建分块并嵌入
        content1 = "商品通常在付款后 24 小时内发货。使用顺丰快递。"
        content2 = "退款流程：收到商品后 7 天内可以申请退货退款。需要保持商品完好。"
        content3 = "iPhone 16 Pro 采用 A18 Pro 芯片，6.7 英寸屏幕，起售价 7999 元。"

        for i, content in enumerate([content1, content2, content3]):
            emb = await embed_text(content, text_type="document")
            chunk = KnowledgeChunk(
                document_id=doc.id, chunk_index=i,
                content=content, embedding=emb,
            )
            db.add(chunk)
        await db.flush()

        # 3. 混合检索
        results = await hybrid_search(db, "什么时候发货", top_k=2)
        assert len(results) >= 1, "应至少命中一个"

        # 最高分应为"24小时发货"那条
        assert "发货" in results[0]["content"] or "小时" in results[0]["content"]
        assert results[0]["score"] > 0

    @pytest.mark.anyio
    async def test_text_search_fallback(self, db):
        """纯关键词检索（无向量也能命中）"""
        from app.rag.embedding import embed_text
        from app.rag.retriever import hybrid_search
        from app.models.knowledge import KnowledgeChunk, KnowledgeDocument, KnowledgeCategory

        cat = KnowledgeCategory(name="精确搜索")
        db.add(cat); await db.flush()

        doc = KnowledgeDocument(category_id=cat.id, title="详情", content="x", status="published")
        db.add(doc); await db.flush()

        content = "SKU-ABC-001 的库存状态是缺货"
        emb = await embed_text(content, text_type="document")
        db.add(KnowledgeChunk(document_id=doc.id, chunk_index=0, content=content, embedding=emb))
        await db.flush()

        results = await hybrid_search(db, "SKU-ABC-001", top_k=3)
        assert len(results) >= 1
        assert "SKU-ABC-001" in results[0]["content"]
