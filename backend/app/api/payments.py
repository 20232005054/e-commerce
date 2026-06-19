"""支付路由（全部需登录）"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.payment import PayRequest
from app.services import payment_service

router = APIRouter(prefix="/api", tags=["支付"])


@router.post("/orders/{order_id}/pay")
async def pay_order(
    order_id: int,
    req: PayRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await payment_service.pay_order(db, user.id, order_id, req.pay_method)
    return APIResponse(data=result, message="支付成功")


@router.get("/payments/{pay_no}")
async def get_payment(
    pay_no: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await payment_service.get_payment(db, user.id, pay_no)
    if not result:
        return APIResponse(code=40400, message="支付记录不存在")
    return APIResponse(data=result)
