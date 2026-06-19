"""优惠券路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.services import coupon_service

router = APIRouter(prefix="/api", tags=["优惠券"])


@router.get("/coupons")
async def list_coupons(db: AsyncSession = Depends(get_db)):
    """可领取的优惠券列表（公开）"""
    coupons = await coupon_service.list_available_coupons(db)
    items = [{
        "id": c.id, "name": c.name, "coupon_type": c.coupon_type,
        "threshold_amount": c.threshold_amount, "discount_value": c.discount_value,
        "total_count": c.total_count, "used_count": c.used_count,
        "start_at": str(c.start_at), "end_at": str(c.end_at), "status": c.status,
    } for c in coupons]
    return APIResponse(data=items)


@router.post("/coupons/{coupon_id}/claim")
async def claim_coupon(
    coupon_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await coupon_service.claim_coupon(db, user.id, coupon_id)
    return APIResponse(data=result, message="领取成功")


@router.get("/users/me/coupons")
async def my_coupons(
    status: str = Query(""),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items = await coupon_service.list_user_coupons(db, user.id, status)
    return APIResponse(data=items)
