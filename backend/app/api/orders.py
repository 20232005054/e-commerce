"""订单路由（全部需登录）"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.order import OrderCreateRequest
from app.services import order_service

router = APIRouter(prefix="/api/orders", tags=["订单"])


@router.post("")
async def create_order(
    req: OrderCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await order_service.create_order(
        db, user.id, req.address_id, req.cart_item_ids, req.user_remark or ""
    )
    return APIResponse(data=result, message="下单成功")


@router.get("")
async def list_orders(
    status: str = Query(""),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = await order_service.list_orders(db, user.id, status, page, page_size)
    return APIResponse(data={"items": items, "total": total, "page": page, "page_size": page_size})


@router.get("/{order_id}")
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = await order_service.get_order_detail(db, user.id, order_id)
    o, items, payment, logs = data["order"], data["items"], data["payment"], data["logs"]

    return APIResponse(data={
        "id": o.id, "order_no": o.order_no, "status": o.status,
        "receiver_name": o.receiver_name, "receiver_phone": o.receiver_phone,
        "receiver_address": o.receiver_address,
        "total_amount": o.total_amount, "discount_amount": o.discount_amount,
        "freight_amount": o.freight_amount, "pay_amount": o.pay_amount,
        "user_remark": o.user_remark,
        "created_at": str(o.created_at) if o.created_at else None,
        "paid_at": str(o.paid_at) if o.paid_at else None,
        "shipped_at": str(o.shipped_at) if o.shipped_at else None,
        "received_at": str(o.received_at) if o.received_at else None,
        "items": [{
            "product_id": i.product_id, "sku_id": i.sku_id,
            "product_title": i.product_title, "product_image": i.product_image,
            "sku_spec": i.sku_spec, "unit_price": i.unit_price,
            "quantity": i.quantity, "total_price": i.total_price,
        } for i in items],
        "payment": {
            "pay_no": payment.pay_no, "pay_method": payment.pay_method,
            "pay_amount": payment.pay_amount, "status": payment.status,
            "paid_at": str(payment.paid_at) if payment.paid_at else None,
        } if payment else None,
        "status_logs": [{
            "from_status": l.from_status, "to_status": l.to_status,
            "remark": l.remark,
            "created_at": str(l.created_at) if l.created_at else None,
        } for l in logs],
    })


@router.put("/{order_id}/cancel")
async def cancel_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await order_service.cancel_order(db, user.id, order_id)
    return APIResponse(message="订单已取消")


@router.put("/{order_id}/receive")
async def receive_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await order_service.receive_order(db, user.id, order_id)
    return APIResponse(message="已确认收货")


@router.put("/{order_id}/return")
async def return_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """用户申请退货"""
    await order_service.return_order(db, user.id, order_id)
    return APIResponse(message="已提交退货申请，等待处理")
