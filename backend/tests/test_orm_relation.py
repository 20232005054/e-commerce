"""步骤3：验证 ForeignKey + relationship"""
import pytest
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.user import User, UserAddress


@pytest.mark.anyio
async def test_foreign_key_relation(db):
    """创建用户 → 创建地址 → 通过关系访问"""
    user = User(username="fk_test", email="fk@x.com", password_hash="hash")
    db.add(user)
    await db.flush()

    addr = UserAddress(
        user_id=user.id,
        receiver_name="张三",
        receiver_phone="13800138000",
        province="浙江",
        city="杭州",
        district="西湖",
        detail="文三路",
    )
    db.add(addr)
    await db.flush()

    # 通过 User 访问 addresses（async 下需要 selectinload 预加载）
    stmt = select(User).where(User.id == user.id).options(selectinload(User.addresses))
    result = await db.execute(stmt)
    u = result.scalar_one()
    assert len(u.addresses) == 1
    assert u.addresses[0].receiver_name == "张三"

    # 通过 Address 访问 User（同样预加载）
    stmt2 = select(UserAddress).where(UserAddress.id == addr.id).options(selectinload(UserAddress.user))
    result2 = await db.execute(stmt2)
    a = result2.scalar_one()
    assert a.user.username == "fk_test"


@pytest.mark.anyio
async def test_cascade_delete_behavior(db):
    """验证删除用户时地址的行为（不级联删除，用户使用软删除）"""
    user = User(username="cascade_test", email="cascade@x.com", password_hash="hash")
    db.add(user)
    await db.flush()

    db.add(UserAddress(
        user_id=user.id, receiver_name="李四", receiver_phone="139",
        province="北京", city="北京", district="朝阳", detail="xxx"
    ))
    await db.flush()

    # 软删除用户后，地址仍然存在（不做级联删除）
    from datetime import datetime, timezone
    user.deleted_at = datetime.now(timezone.utc)
    await db.flush()

    # 地址还在
    result = await db.execute(
        select(UserAddress).where(UserAddress.user_id == user.id)
    )
    addrs = result.scalars().all()
    assert len(addrs) == 1
