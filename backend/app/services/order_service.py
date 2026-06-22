"""订单业务逻辑：创建（锁库存+快照）、列表、详情、取消、收货"""
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InsufficientStock, NotFound
from app.models.cart import CartItem
from app.models.order import Order, OrderItem, OrderStatusLog
from app.models.payment import Payment
from app.models.product import ProductSku
from app.models.user import UserAddress


def _gen_order_no() -> str:
    """生成订单号：时间戳 + 6 位随机数"""
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    rand = str(random.randint(100000, 999999))
    return f"{now}{rand}"


# ---- 创建订单 ----
async def create_order(db: AsyncSession, user_id: int, address_id: int,
                       cart_item_ids: list[int], user_remark: str = "") -> dict:
    # 1. 验证地址
    addr = await _get_address(db, address_id, user_id)

    # 2. 获取购物车项（验证属于当前用户）
    if not cart_item_ids:
        raise NotFound("未选择结算商品")

    cart_items_result = await db.execute(
        select(CartItem).where(
            CartItem.id.in_(cart_item_ids),
            CartItem.user_id == user_id,
        )
    )
    cart_items = list(cart_items_result.scalars().all())
    if not cart_items:
        raise NotFound("购物车项不存在")

    # 3. 锁库存（SELECT FOR UPDATE）
    sku_ids = [item.sku_id for item in cart_items]
    skus_result = await db.execute(
        select(ProductSku).where(ProductSku.id.in_(sku_ids)).with_for_update()
    )
    skus = {sku.id: sku for sku in skus_result.scalars().all()}

    for item in cart_items:
        sku = skus.get(item.sku_id)
        if not sku or sku.stock < item.quantity:
            raise InsufficientStock(item.sku_id)

    # 4. 计算金额
    total_amount = sum(item.price * item.quantity for item in cart_items)

    # 5. 创建订单
    order = Order(
        order_no=_gen_order_no(),
        user_id=user_id,
        status="pending_pay",
        receiver_name=addr.receiver_name,
        receiver_phone=addr.receiver_phone,
        receiver_address=f"{addr.province}{addr.city}{addr.district} {addr.detail}",
        total_amount=total_amount,
        pay_amount=total_amount,  # 暂不考虑优惠券
        user_remark=user_remark,
    )
    db.add(order)
    await db.flush()

    # 6. 创建订单明细 + 扣库存
    for item in cart_items:
        sku = skus[item.sku_id]
        sku.stock -= item.quantity
        db.add(sku)

        order_item = OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            sku_id=item.sku_id,
            quantity=item.quantity,
            product_title=item.product_title,
            product_image=item.product_image,
            sku_spec=item.sku_spec,
            unit_price=item.price,
            total_price=item.price * item.quantity,
        )
        db.add(order_item)

    # 7. 创建状态日志
    db.add(OrderStatusLog(order_id=order.id, to_status="pending_pay", operator="user"))

    # 8. 创建支付记录
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    db.add(Payment(
        order_id=order.id,
        pay_no=f"PAY{order.order_no}",
        pay_method="mock",
        pay_amount=total_amount,
        expire_at=expire_at,
    ))

    # 9. 清除已结算的购物车项 + Redis 缓存
    for item in cart_items:
        await db.delete(item)
    try:
        from app.core.redis import get_redis
        r = await get_redis()
        await r.delete(f"cart:user:{user_id}")
    except Exception:
        pass

    await db.flush()

    return {
        "order_id": order.id,
        "order_no": order.order_no,
        "pay_amount": order.pay_amount,
        "pay_expire_at": expire_at.isoformat(),
    }


# ---- 订单列表 ----
async def list_orders(db: AsyncSession, user_id: int, status: str = "",
                      page: int = 1, page_size: int = 10) -> tuple[list, int]:
    conditions = [Order.user_id == user_id, Order.deleted_at.is_(None)]
    if status:
        conditions.append(Order.status == status)

    # 总数
    count_result = await db.execute(select(func.count()).select_from(Order).where(*conditions))
    total = count_result.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Order).where(*conditions)
        .order_by(Order.created_at.desc())
        .offset(offset).limit(page_size)
    )
    orders = result.scalars().all()

    # 统计每个订单的商品种类数
    items = []
    for o in orders:
        count_r = await db.execute(
            select(func.count()).select_from(OrderItem).where(OrderItem.order_id == o.id)
        )
        item_count = count_r.scalar() or 0
        items.append({
            "id": o.id, "order_no": o.order_no, "status": o.status,
            "total_amount": o.total_amount, "pay_amount": o.pay_amount,
            "receiver_name": o.receiver_name, "item_count": item_count,
            "created_at": o.created_at,
        })

    return items, total


# ---- 订单详情 ----
async def get_order_detail(db: AsyncSession, user_id: int, order_id: int) -> dict:
    order = await _get_order(db, order_id, user_id)

    # 订单明细
    items_result = await db.execute(
        select(OrderItem).where(OrderItem.order_id == order.id)
    )
    items = items_result.scalars().all()

    # 支付记录
    pay_result = await db.execute(
        select(Payment).where(Payment.order_id == order.id)
    )
    payment = pay_result.scalar_one_or_none()

    # 状态日志
    logs_result = await db.execute(
        select(OrderStatusLog).where(OrderStatusLog.order_id == order.id)
        .order_by(OrderStatusLog.created_at)
    )
    logs = logs_result.scalars().all()

    return {
        "order": order,
        "items": items,
        "payment": payment,
        "logs": logs,
    }


# ---- 取消订单 ----
async def cancel_order(db: AsyncSession, user_id: int, order_id: int) -> None:
    order = await _get_order(db, order_id, user_id)
    if order.status != "pending_pay":
        raise NotFound("只能取消待付款的订单")

    order.status = "cancelled"
    order.cancelled_at = datetime.now(timezone.utc)
    db.add(order)

    # 恢复库存
    items_result = await db.execute(select(OrderItem).where(OrderItem.order_id == order.id))
    for item in items_result.scalars().all():
        sku_result = await db.execute(select(ProductSku).where(ProductSku.id == item.sku_id))
        sku = sku_result.scalar_one_or_none()
        if sku:
            sku.stock += item.quantity
            db.add(sku)

    db.add(OrderStatusLog(order_id=order.id, from_status="pending_pay", to_status="cancelled", operator="user"))
    await db.flush()


# ---- 确认收货 ----
async def receive_order(db: AsyncSession, user_id: int, order_id: int) -> None:
    order = await _get_order(db, order_id, user_id)
    if order.status != "shipped":
        raise NotFound("只能确认已发货的订单")

    now = datetime.now(timezone.utc)
    order.status = "completed"
    order.received_at = now
    order.completed_at = now
    db.add(order)
    db.add(OrderStatusLog(order_id=order.id, from_status="shipped", to_status="completed", operator="user"))
    await db.flush()


async def return_order(db: AsyncSession, user_id: int, order_id: int) -> None:
    """用户申请退货 — completed/paid/shipped → returning"""
    order = await _get_order(db, order_id, user_id)
    if order.status not in ("completed", "paid", "shipped"):
        raise NotFound("当前状态不支持申请退货")

    from_status = order.status
    order.status = "returning"
    db.add(order)
    db.add(OrderStatusLog(order_id=order.id, from_status=from_status, to_status="returning", operator="user"))
    await db.flush()


async def complete_return(db: AsyncSession, order_id: int) -> None:
    """管理员确认退货 — returning → returned + 恢复库存 + 退款"""
    order_result = await db.execute(
        select(Order).where(Order.id == order_id, Order.deleted_at.is_(None))
    )
    order = order_result.scalar_one_or_none()
    if not order:
        raise NotFound("订单不存在")
    if order.status != "returning":
        raise NotFound("只能确认退货中的订单")

    order.status = "returned"
    db.add(order)

    # 恢复库存
    items_result = await db.execute(select(OrderItem).where(OrderItem.order_id == order_id))
    for item in items_result.scalars().all():
        sku_r = await db.execute(select(ProductSku).where(ProductSku.id == item.sku_id))
        sku = sku_r.scalar_one_or_none()
        if sku:
            sku.stock += item.quantity
            db.add(sku)

    # 更新支付为退款
    pay_r = await db.execute(select(Payment).where(Payment.order_id == order_id))
    payment = pay_r.scalar_one_or_none()
    if payment:
        payment.status = "refunded"
        db.add(payment)

    db.add(OrderStatusLog(order_id=order.id, from_status="returning", to_status="returned", operator="admin"))
    await db.flush()


# ---- 内部工具 ----
async def _get_address(db: AsyncSession, addr_id: int, user_id: int) -> UserAddress:
    result = await db.execute(
        select(UserAddress).where(
            UserAddress.id == addr_id, UserAddress.user_id == user_id,
            UserAddress.deleted_at.is_(None),
        )
    )
    addr = result.scalar_one_or_none()
    if not addr:
        raise NotFound("地址不存在")
    return addr


async def _get_order(db: AsyncSession, order_id: int, user_id: int) -> Order:
    result = await db.execute(
        select(Order).where(
            Order.id == order_id, Order.user_id == user_id,
            Order.deleted_at.is_(None),
        )
    )
    order = result.scalar_one_or_none()
    if not order:
        raise NotFound("订单不存在")
    return order
