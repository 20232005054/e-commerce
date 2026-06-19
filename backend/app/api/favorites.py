"""收藏路由（全部需登录）"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.favorite import FavoriteCreate
from app.services import favorite_service

router = APIRouter(prefix="/api/favorites", tags=["收藏"])


@router.get("")
async def list_my_favorites(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items = await favorite_service.list_favorites(db, user.id)
    return APIResponse(data=items)


@router.post("")
async def add_favorite(
    req: FavoriteCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await favorite_service.add_favorite(db, user.id, req.product_id)
    return APIResponse(data=result, message="收藏成功")


@router.delete("/{product_id}")
async def remove_favorite(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await favorite_service.remove_favorite(db, user.id, product_id)
    return APIResponse(message="已取消收藏")
