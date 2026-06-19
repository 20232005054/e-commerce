"""支付业务逻辑"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.models.order import Order, OrderStatusLog
from app.models.payment import Payment


async def pay_order(db: AsyncSession, user_id: int, order_id: int, pay_method: str) -> dict:
    """模拟支付"""
    # 验证订单
    result = await db.execute(
        select(Order).where(Order.id == order_id, Order.user_id == user_id, Order.deleted_at.is_(None))
    )
    order = result.scalar_one_or_none()
    if not order:
        raise NotFound("订单不存在")
    if order.status != "pending_pay":
        raise NotFound("订单状态不允许支付")

    # 获取支付记录
    pay_result = await db.execute(select(Payment).where(Payment.order_id == order_id))
    payment = pay_result.scalar_one_or_none()
    if not payment:
        raise NotFound("支付记录不存在")
    if payment.status == "success":
        raise NotFound("订单已支付")

    now = datetime.now(timezone.utc)

    # 模拟支付成功
    payment.status = "success"
    payment.pay_method = pay_method
    payment.paid_at = now
    db.add(payment)

    # 更新订单状态
    order.status = "paid"
    order.paid_at = now
    db.add(order)

    # 状态日志
    db.add(OrderStatusLog(
        order_id=order.id, from_status="pending_pay", to_status="paid", operator="user"
    ))

    await db.flush()

    return {
        "pay_no": payment.pay_no,
        "pay_amount": payment.pay_amount,
        "status": payment.status,
        "paid_at": str(now),
    }


async def get_payment(db: AsyncSession, user_id: int, pay_no: str) -> dict | None:
    """查询支付状态"""
    result = await db.execute(
        select(Payment).join(Order, Payment.order_id == Order.id).where(
            Payment.pay_no == pay_no, Order.user_id == user_id,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        return None
    return {
        "pay_no": payment.pay_no,
        "pay_method": payment.pay_method,
        "pay_amount": payment.pay_amount,
        "status": payment.status,
        "paid_at": str(payment.paid_at) if payment.paid_at else None,
    }
