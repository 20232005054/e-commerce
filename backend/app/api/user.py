"""用户路由：个人资料 + 地址管理（全部需登录）"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.user import (
    AddressCreate, AddressResponse, AddressUpdate,
    UserProfile, UserProfileUpdate,
)
from app.services import user_service

router = APIRouter(prefix="/api/users", tags=["用户"])


# ---- Profile ----
@router.get("/me")
async def get_me(
    user: User = Depends(get_current_user),
):
    """获取当前用户信息"""
    return APIResponse(data=UserProfile.model_validate(user).model_dump())


@router.put("/me")
async def update_me(
    data: UserProfileUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """修改个人资料"""
    updated = await user_service.update_profile(db, user, data)
    return APIResponse(data=UserProfile.model_validate(updated).model_dump())


# ---- Addresses ----
@router.get("/me/addresses")
async def list_addresses(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """地址列表"""
    addrs = await user_service.list_addresses(db, user.id)
    return APIResponse(data=[AddressResponse.model_validate(a).model_dump() for a in addrs])


@router.post("/me/addresses")
async def create_address(
    data: AddressCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """新增地址"""
    addr = await user_service.create_address(db, user.id, data)
    return APIResponse(data=AddressResponse.model_validate(addr).model_dump())


@router.put("/me/addresses/{addr_id}")
async def update_address(
    addr_id: int,
    data: AddressUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """修改地址"""
    addr = await user_service.update_address(db, addr_id, user.id, data)
    return APIResponse(data=AddressResponse.model_validate(addr).model_dump())


@router.delete("/me/addresses/{addr_id}")
async def delete_address(
    addr_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """删除地址（软删除）"""
    await user_service.delete_address(db, addr_id, user.id)
    return APIResponse(message="已删除")


@router.put("/me/addresses/{addr_id}/default")
async def set_default_address(
    addr_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """设为默认地址"""
    await user_service.set_default(db, addr_id, user.id)
    return APIResponse(message="已设为默认")
