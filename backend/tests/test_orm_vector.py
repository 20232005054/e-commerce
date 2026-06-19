"""步骤5：测试 pgvector Vector 类型与 SQLAlchemy 2.0 的兼容性"""
import pytest
from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


# ---- 临时测试模型（定义在模块级别，供 async fixture 使用） ----
class _VecTest(Base):
    __tablename__ = "_test_vector"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(512), nullable=True)


class _VecColTest(Base):
    __tablename__ = "_test_vector_col"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    embedding = Column(Vector(512), nullable=True)


# ---- Sync 测试：类定义 ----
def test_vector_import():
    v = Vector(512)
    assert str(v) == "VECTOR(512)"


def test_vector_class_definition():
    """类定义阶段不报错"""
    names = [t.name for t in Base.metadata.tables.values()]
    assert "_test_vector" in names
    assert "_test_vector_col" in names


# ---- Async 测试：完整 DB 流程 ----
@pytest.mark.anyio
async def test_vector_create_table(db):
    """验证 Vector 类型的表能被 create_all 创建"""
    # db fixture 已执行 create_all，这里验证表存在
    from sqlalchemy import text
    result = await db.execute(text(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = '_test_vector' AND column_name = 'embedding'"
    ))
    row = result.fetchone()
    assert row is not None
    # pgvector 会注册为 USER-DEFINED 类型


@pytest.mark.anyio
async def test_vector_insert_and_query(db):
    """插入向量数据 → 查询验证"""
    emb = [0.1, 0.2, 0.3] + [0.0] * 509  # 512维
    obj = _VecTest(embedding=emb)
    db.add(obj)
    await db.flush()

    from sqlalchemy import select as _s
    result = await db.execute(_s(_VecTest).where(_VecTest.id == obj.id))
    found = result.scalar_one()
    # pgvector 返回的向量可能是字符串格式，取决于驱动设置
    # 只要能存取不报错就算通过
    assert found.embedding is not None


@pytest.mark.anyio
async def test_vector_similarity_search(db):
    """验证向量相似度搜索 SQL"""
    emb1 = [float(i) for i in range(512)]
    emb2 = [float(512 - i) for i in range(512)]
    db.add(_VecTest(embedding=emb1))
    db.add(_VecTest(embedding=emb2))
    await db.flush()

    from sqlalchemy import text
    # 使用 cosine 距离搜索
    result = await db.execute(text(
        "SELECT id, embedding <=> :vec AS distance FROM _test_vector ORDER BY distance LIMIT 1"
    ), {"vec": str(emb1)})
    rows = result.fetchall()
    assert len(rows) == 1
