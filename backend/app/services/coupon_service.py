"""优惠券业务逻辑"""
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, NotFound
from app.models.coupon import Coupon, UserCoupon


async def list_available_coupons(db: AsyncSession) -> list[Coupon]:
    """可领取的优惠券（在有效期内 + 未领完）"""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Coupon).where(
            Coupon.status == "active",
            Coupon.start_at <= now,
            Coupon.end_at >= now,
        )
    )
    coupons = result.scalars().all()
    # 过滤已领完的
    return [c for c in coupons if c.total_count is None or c.used_count < c.total_count]


async def claim_coupon(db: AsyncSession, user_id: int, coupon_id: int) -> dict:
    """领取优惠券"""
    from datetime import datetime, timezone

    # 验证优惠券有效
    coupon = await db.execute(select(Coupon).where(Coupon.id == coupon_id))
    coupon = coupon.scalar_one_or_none()
    if not coupon or coupon.status != "active":
        raise NotFound("优惠券不存在")

    now = datetime.now(timezone.utc)
    if now < coupon.start_at or now > coupon.end_at:
        raise NotFound("不在领取时间内")

    if coupon.total_count and coupon.used_count >= coupon.total_count:
        raise NotFound("已被领完")

    # 每人限领
    count_result = await db.execute(
        select(func.count()).select_from(UserCoupon).where(
            UserCoupon.user_id == user_id, UserCoupon.coupon_id == coupon_id,
        )
    )
    if (count_result.scalar() or 0) >= coupon.per_user_limit:
        raise DuplicateEntry("已领取过该优惠券")

    # 发放
    uc = UserCoupon(user_id=user_id, coupon_id=coupon_id)
    db.add(uc)

    # 更新已领取数
    coupon.used_count = (coupon.used_count or 0) + 1
    db.add(coupon)

    await db.flush()
    return {"id": uc.id, "coupon_id": coupon_id}


async def list_user_coupons(db: AsyncSession, user_id: int, status: str = "") -> list[dict]:
    """我的优惠券"""
    conditions = [UserCoupon.user_id == user_id]
    if status:
        conditions.append(UserCoupon.status == status)

    result = await db.execute(
        select(UserCoupon, Coupon)
        .join(Coupon, UserCoupon.coupon_id == Coupon.id)
        .where(*conditions)
        .order_by(UserCoupon.created_at.desc())
    )
    rows = result.all()
    return [
        {
            "id": uc.id, "coupon_id": uc.coupon_id,
            "coupon_name": c.name, "coupon_type": c.coupon_type,
            "threshold_amount": c.threshold_amount,
            "discount_value": c.discount_value,
            "status": uc.status,
            "used_at": str(uc.used_at) if uc.used_at else None,
            "created_at": str(uc.created_at) if uc.created_at else None,
        }
        for uc, c in rows
    ]
