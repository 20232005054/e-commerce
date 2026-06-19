"""步骤4：验证 JSONB 类型兼容性"""
import pytest
from sqlalchemy import Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


# 临时测试模型（不污染正式模型）
class JsonbTest(Base):
    __tablename__ = "_test_jsonb"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tags: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    desc: Mapped[str] = mapped_column(Text, default="")


@pytest.mark.anyio
async def test_jsonb_insert_and_query(db):
    """插入 JSONB 数据 → 查询验证"""
    obj = JsonbTest(tags=["phone", "hot"], meta={"color": "red", "size": 12})
    db.add(obj)
    await db.flush()

    # 查询验证
    result = await db.execute(
        db.execute.__func__ is not None and __import__("sqlalchemy").select(JsonbTest).where(JsonbTest.id == obj.id)
    )
    from sqlalchemy import select as _s
    result = await db.execute(_s(JsonbTest).where(JsonbTest.id == obj.id))
    found = result.scalar_one()

    assert found.tags == ["phone", "hot"]
    assert found.meta["color"] == "red"
    assert found.meta["size"] == 12


@pytest.mark.anyio
async def test_jsonb_default_dict(db):
    """默认值为空的 JSONB 列"""
    obj = JsonbTest(desc="test")
    db.add(obj)
    await db.flush()

    from sqlalchemy import select as _s
    result = await db.execute(_s(JsonbTest).where(JsonbTest.id == obj.id))
    found = result.scalar_one()
    assert found.meta == {}
    assert found.tags is None
