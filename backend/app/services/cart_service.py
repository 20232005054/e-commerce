"""购物车业务逻辑 — Redis 热读 + DB 持久化双写"""
import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.core.redis import get_redis
from app.models.cart import CartItem
from app.models.product import ProductSku, Product

REDIS_KEY_PREFIX = "cart:user:"


def _cart_key(user_id: int) -> str:
    return f"{REDIS_KEY_PREFIX}{user_id}"


# ---- Redis ↔ DB 同步 ----

def _item_to_dict(item: CartItem) -> dict:
    return {
        "id": item.id, "sku_id": item.sku_id, "product_id": item.product_id,
        "product_title": item.product_title, "product_image": item.product_image,
        "sku_spec": item.sku_spec, "price": item.price,
        "quantity": item.quantity, "is_selected": item.is_selected,
    }


async def _sync_db_to_redis(db: AsyncSession, user_id: int) -> list[dict]:
    """从 DB 加载购物车 → 写入 Redis"""
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id).order_by(CartItem.created_at.desc())
    )
    items = list(result.scalars().all())
    data = [_item_to_dict(i) for i in items]
    try:
        r = await get_redis()
        await r.set(_cart_key(user_id), json.dumps(data, ensure_ascii=False), ex=3600)
    except Exception:
        pass  # Redis 不可用时降级为纯 DB
    return data


async def _invalidate_cache(user_id: int):
    try:
        r = await get_redis()
        await r.delete(_cart_key(user_id))
    except Exception:
        pass


# ---- Service API ----

async def list_cart(db: AsyncSession, user_id: int) -> list[dict]:
    """购物车列表（Redis 优先，故障降级到 DB）"""
    try:
        r = await get_redis()
        raw = await r.get(_cart_key(user_id))
        if raw:
            return json.loads(raw)
    except Exception:
        pass  # Redis 挂了 → 走 DB

    # Redis miss 或故障 → 从 DB 加载并同步
    return await _sync_db_to_redis(db, user_id)


async def add_item(db: AsyncSession, user_id: int, sku_id: int, quantity: int) -> CartItem:
    sku = await _get_sku(db, sku_id)
    product = await _get_product(db, sku.product_id)

    existing = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.sku_id == sku_id)
    )
    item = existing.scalar_one_or_none()
    if item:
        item.quantity += quantity
        item.price = sku.price
        db.add(item)
        await db.flush()
    else:
        item = CartItem(
            user_id=user_id, product_id=sku.product_id, sku_id=sku_id,
            quantity=quantity, product_title=product.title,
            product_image=product.main_image, sku_spec=sku.spec_desc, price=sku.price,
        )
        db.add(item)
        await db.flush()

    await _invalidate_cache(user_id)
    return item


async def update_quantity(db: AsyncSession, user_id: int, sku_id: int, quantity: int) -> CartItem | None:
    item = await _get_cart_item(db, user_id, sku_id)
    if quantity <= 0:
        await db.delete(item)
        await db.flush()
        await _invalidate_cache(user_id)
        return None
    item.quantity = quantity
    db.add(item)
    await db.flush()
    await _invalidate_cache(user_id)
    return item


async def toggle_select(db: AsyncSession, user_id: int, sku_id: int, is_selected: bool) -> CartItem:
    item = await _get_cart_item(db, user_id, sku_id)
    item.is_selected = is_selected
    db.add(item)
    await db.flush()
    await _invalidate_cache(user_id)
    return item


async def remove_item(db: AsyncSession, user_id: int, sku_id: int) -> None:
    item = await _get_cart_item(db, user_id, sku_id)
    await db.delete(item)
    await db.flush()
    await _invalidate_cache(user_id)


async def clear_selected(db: AsyncSession, user_id: int) -> int:
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.is_selected == True)
    )
    items = result.scalars().all()
    for item in items:
        await db.delete(item)
    await db.flush()
    await _invalidate_cache(user_id)
    return len(items)


async def get_selected_amount(db: AsyncSession, user_id: int) -> float:
    items = await list_cart(db, user_id)  # 复用 Redis 缓存
    return sum(i["price"] * i["quantity"] for i in items if i["is_selected"])


async def get_stock_for_items(db: AsyncSession, items: list) -> dict[int, int]:
    sku_ids = list({i["sku_id"] if isinstance(i, dict) else i.sku_id for i in items})
    if not sku_ids:
        return {}
    result = await db.execute(select(ProductSku).where(ProductSku.id.in_(sku_ids)))
    return {sku.id: sku.stock for sku in result.scalars().all()}


# ---- 内部工具 ----
async def _get_sku(db: AsyncSession, sku_id: int) -> ProductSku:
    result = await db.execute(
        select(ProductSku).where(ProductSku.id == sku_id, ProductSku.deleted_at.is_(None))
    )
    sku = result.scalar_one_or_none()
    if not sku:
        raise NotFound("SKU 不存在")
    return sku


async def _get_product(db: AsyncSession, product_id: int) -> Product:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product:
        raise NotFound("商品不存在")
    return product


async def _get_cart_item(db: AsyncSession, user_id: int, sku_id: int) -> CartItem:
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.sku_id == sku_id)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise NotFound("购物车项不存在")
    return item
