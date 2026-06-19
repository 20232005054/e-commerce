"""用户业务逻辑：个人资料 + 地址管理"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.models.user import User, UserAddress
from app.schemas.user import AddressCreate, AddressUpdate, UserProfileUpdate


# ---- Profile ----
async def get_profile(db: AsyncSession, user: User) -> User:
    """返回当前用户完整信息"""
    return user


async def update_profile(db: AsyncSession, user: User, data: UserProfileUpdate) -> User:
    """更新个人资料"""
    update_dict = data.model_dump(exclude_unset=True)
    for k, v in update_dict.items():
        setattr(user, k, v)
    db.add(user)
    await db.flush()
    return user


# ---- Addresses ----
async def list_addresses(db: AsyncSession, user_id: int) -> list[UserAddress]:
    result = await db.execute(
        select(UserAddress).where(
            UserAddress.user_id == user_id,
            UserAddress.deleted_at.is_(None),
        ).order_by(UserAddress.is_default.desc(), UserAddress.created_at.desc())
    )
    return list(result.scalars().all())


async def create_address(db: AsyncSession, user_id: int, data: AddressCreate) -> UserAddress:
    # 如果设为默认，先取消其他默认
    if data.is_default:
        await _clear_default(db, user_id)

    addr = UserAddress(user_id=user_id, **data.model_dump())
    db.add(addr)
    await db.flush()
    return addr


async def update_address(db: AsyncSession, addr_id: int, user_id: int, data: AddressUpdate) -> UserAddress:
    addr = await _get_address(db, addr_id, user_id)

    update_dict = data.model_dump(exclude_unset=True)
    if update_dict.get("is_default"):
        await _clear_default(db, user_id)
    for k, v in update_dict.items():
        setattr(addr, k, v)

    db.add(addr)
    await db.flush()
    return addr


async def delete_address(db: AsyncSession, addr_id: int, user_id: int) -> None:
    addr = await _get_address(db, addr_id, user_id)
    from datetime import datetime, timezone
    addr.deleted_at = datetime.now(timezone.utc)
    db.add(addr)
    await db.flush()


async def set_default(db: AsyncSession, addr_id: int, user_id: int) -> None:
    addr = await _get_address(db, addr_id, user_id)
    await _clear_default(db, user_id)
    addr.is_default = True
    db.add(addr)
    await db.flush()


# ---- 内部工具 ----
async def _get_address(db: AsyncSession, addr_id: int, user_id: int) -> UserAddress:
    result = await db.execute(
        select(UserAddress).where(
            UserAddress.id == addr_id,
            UserAddress.user_id == user_id,
            UserAddress.deleted_at.is_(None),
        )
    )
    addr = result.scalar_one_or_none()
    if not addr:
        raise NotFound("地址不存在")
    return addr


async def _clear_default(db: AsyncSession, user_id: int) -> None:
    """取消该用户所有默认地址"""
    result = await db.execute(
        select(UserAddress).where(
            UserAddress.user_id == user_id,
            UserAddress.is_default == True,
        )
    )
    for addr in result.scalars().all():
        addr.is_default = False
        db.add(addr)
