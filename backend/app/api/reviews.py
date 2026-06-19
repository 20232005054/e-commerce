"""评价路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.review import ReviewCreate
from app.services import review_service

router = APIRouter(prefix="/api/products", tags=["评价"])


@router.get("/{product_id}/reviews")
async def list_reviews(
    product_id: int,
    rating: int = Query(0, ge=0, le=5),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """商品评价列表 + 评分统计（公开）"""
    items, stats, total = await review_service.list_reviews(
        db, product_id, rating, page, page_size
    )
    return APIResponse(data={
        "items": items, "rating_stats": stats, "total": total,
        "page": page, "page_size": page_size,
    })


@router.post("/{product_id}/reviews")
async def create_review(
    product_id: int,
    req: ReviewCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """发表评价（需登录+已购买）"""
    result = await review_service.create_review(
        db, user.id, product_id, req.order_id, req.sku_id,
        req.rating, req.content or "", req.images, req.is_anonymous,
    )
    return APIResponse(data=result, message="评价成功")
