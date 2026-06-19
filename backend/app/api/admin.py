"""管理员路由（全部需管理员权限）"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_admin_user
from app.models.user import User
from app.schemas.admin import BrandCreate, BrandUpdate, CategoryCreate, CategoryUpdate
from app.schemas.common import APIResponse
from app.services import admin_service

router = APIRouter(prefix="/api/admin", tags=["管理后台"])


# ---- Category ----
@router.post("/categories")
async def create_category(
    req: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    cat = await admin_service.create_category(db, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": cat.id, "name": cat.name})


@router.put("/categories/{cat_id}")
async def update_category(
    cat_id: int,
    req: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    cat = await admin_service.update_category(db, cat_id, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": cat.id, "name": cat.name})


@router.delete("/categories/{cat_id}")
async def delete_category(
    cat_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    await admin_service.delete_category(db, cat_id)
    return APIResponse(message="已删除")


# ---- Brand ----
@router.post("/brands")
async def create_brand(
    req: BrandCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    brand = await admin_service.create_brand(db, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": brand.id, "name": brand.name})


@router.put("/brands/{brand_id}")
async def update_brand(
    brand_id: int,
    req: BrandUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    brand = await admin_service.update_brand(db, brand_id, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": brand.id, "name": brand.name})


@router.delete("/brands/{brand_id}")
async def delete_brand(
    brand_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    await admin_service.delete_brand(db, brand_id)
    return APIResponse(message="已删除")
