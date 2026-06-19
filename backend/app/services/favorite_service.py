"""收藏业务逻辑"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, NotFound
from app.models.favorite import UserFavorite
from app.models.product import Product


async def list_favorites(db: AsyncSession, user_id: int) -> list[dict]:
    """返回收藏列表，join 商品冗余字段避免 N+1"""
    result = await db.execute(
        select(UserFavorite, Product)
        .join(Product, UserFavorite.product_id == Product.id)
        .where(UserFavorite.user_id == user_id)
        .order_by(UserFavorite.created_at.desc())
    )
    rows = result.all()
    return [
        {
            "id": fav.id,
            "product_id": fav.product_id,
            "product_title": prod.title,
            "product_image": prod.main_image,
            "min_price": prod.min_price,
            "created_at": fav.created_at,
        }
        for fav, prod in rows
    ]


async def add_favorite(db: AsyncSession, user_id: int, product_id: int) -> dict:
    # 检查商品存在
    prod = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    if not prod.scalar_one_or_none():
        raise NotFound("商品不存在")

    # 检查重复
    existing = await db.execute(
        select(UserFavorite).where(
            UserFavorite.user_id == user_id,
            UserFavorite.product_id == product_id,
        )
    )
    if existing.scalar_one_or_none():
        raise DuplicateEntry("已收藏该商品")

    fav = UserFavorite(user_id=user_id, product_id=product_id)
    db.add(fav)
    await db.flush()
    return {"id": fav.id, "product_id": fav.product_id}


async def remove_favorite(db: AsyncSession, user_id: int, product_id: int) -> None:
    result = await db.execute(
        select(UserFavorite).where(
            UserFavorite.user_id == user_id,
            UserFavorite.product_id == product_id,
        )
    )
    fav = result.scalar_one_or_none()
    if not fav:
        raise NotFound("收藏不存在")
    await db.delete(fav)
    await db.flush()
