"""步骤2：验证最简 ORM 映射 —— 只有基础类型"""
import pytest
from sqlalchemy import select

from app.models.user import User


@pytest.mark.anyio
async def test_create_user(db):
    """最简测试：创建用户 + 查询"""
    user = User(
        username="test1",
        email="test1@example.com",
        password_hash="hashed_xxx",
        nickname="测试",
    )
    db.add(user)
    await db.flush()

    assert user.id is not None
    assert user.created_at is not None

    result = await db.execute(select(User).where(User.username == "test1"))
    found = result.scalar_one()
    assert found.email == "test1@example.com"


@pytest.mark.anyio
async def test_unique_constraint(db):
    """验证 unique 约束生效"""
    db.add(User(username="u1", email="u1@x.com", password_hash="x"))
    await db.flush()

    db.add(User(username="u1", email="u2@x.com", password_hash="x"))
    with pytest.raises(Exception):
        await db.flush()


@pytest.mark.anyio
async def test_soft_delete(db):
    """验证软删除字段"""
    user = User(username="u3", email="u3@x.com", password_hash="x")
    db.add(user)
    await db.flush()

    from datetime import datetime, timezone
    user.deleted_at = datetime.now(timezone.utc)
    await db.flush()

    result = await db.execute(
        select(User).where(User.username == "u3", User.deleted_at.is_(None))
    )
    assert result.scalar_one_or_none() is None  # 被软删，查不到
