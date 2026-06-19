"""评价业务逻辑"""
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, NotFound
from app.models.order import Order, OrderItem
from app.models.product import Product, ProductReview, ProductSku


async def create_review(db: AsyncSession, user_id: int, product_id: int,
                        order_id: int, sku_id: int, rating: int,
                        content: str, images: list, is_anonymous: bool) -> dict:
    # 验证订单属于当前用户且已支付
    order_result = await db.execute(
        select(Order).where(Order.id == order_id, Order.user_id == user_id)
    )
    order = order_result.scalar_one_or_none()
    if not order:
        raise NotFound("订单不存在")
    if order.status not in ("paid", "shipped", "received", "completed"):
        raise NotFound("订单未支付，不能评价")

    # 验证订单中有该 SKU
    item_result = await db.execute(
        select(OrderItem).where(
            OrderItem.order_id == order_id,
            OrderItem.sku_id == sku_id,
            OrderItem.product_id == product_id,
        )
    )
    if not item_result.scalar_one_or_none():
        raise NotFound("订单中无该商品")

    # 防重复评价
    existing = await db.execute(
        select(ProductReview).where(
            ProductReview.order_id == order_id,
            ProductReview.product_id == product_id,
            ProductReview.user_id == user_id,
            ProductReview.deleted_at.is_(None),
        )
    )
    if existing.scalar_one_or_none():
        raise DuplicateEntry("已评价过该商品")

    # 创建评价
    review = ProductReview(
        product_id=product_id, user_id=user_id, order_id=order_id,
        rating=rating, content=content, images=images,
        is_anonymous=is_anonymous,
        user_nickname="匿名用户" if is_anonymous else None,
    )
    db.add(review)
    await db.flush()

    # 更新商品评价计数和评分
    await _update_product_stats(db, product_id)

    return {"id": review.id, "rating": review.rating}


async def list_reviews(db: AsyncSession, product_id: int, rating: int = 0,
                       page: int = 1, page_size: int = 10) -> tuple[list, dict, int]:
    """商品评价列表 + 评分统计"""
    conditions = [ProductReview.product_id == product_id, ProductReview.deleted_at.is_(None)]
    if rating:
        conditions.append(ProductReview.rating == rating)

    # 评分统计
    stats_result = await db.execute(
        select(ProductReview.rating, func.count()).where(
            ProductReview.product_id == product_id, ProductReview.deleted_at.is_(None)
        ).group_by(ProductReview.rating)
    )
    counts = {str(r): 0 for r in range(1, 6)}
    for r, c in stats_result.all():
        counts[str(r)] = c

    avg_result = await db.execute(
        select(func.avg(ProductReview.rating)).where(
            ProductReview.product_id == product_id, ProductReview.deleted_at.is_(None)
        )
    )
    avg = round(float(avg_result.scalar() or 0), 1)

    # 总数
    count_result = await db.execute(
        select(func.count()).select_from(ProductReview).where(*conditions)
    )
    total = count_result.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(
        select(ProductReview).where(*conditions)
        .order_by(ProductReview.created_at.desc())
        .offset(offset).limit(page_size)
    )
    reviews = result.scalars().all()

    items = [{
        "id": r.id, "rating": r.rating, "content": r.content,
        "images": r.images or [],
        "user_nickname": "匿名" if r.is_anonymous else (r.user_nickname or "用户"),
        "user_avatar": r.user_avatar,
        "reply_content": r.reply_content,
        "created_at": str(r.created_at) if r.created_at else None,
    } for r in reviews]

    return items, {"avg": avg, "counts": counts}, total


async def _update_product_stats(db: AsyncSession, product_id: int):
    """更新商品的平均评分和评价数"""
    result = await db.execute(
        select(func.count(), func.avg(ProductReview.rating)).where(
            ProductReview.product_id == product_id, ProductReview.deleted_at.is_(None)
        )
    )
    cnt, avg = result.one()
    prod = await db.execute(select(Product).where(Product.id == product_id))
    product = prod.scalar_one_or_none()
    if product:
        product.review_count = cnt or 0
        product.avg_rating = round(float(avg or 0), 1)
        db.add(product)
