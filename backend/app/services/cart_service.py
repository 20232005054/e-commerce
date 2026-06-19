"""购物车业务逻辑"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.models.cart import CartItem
from app.models.product import ProductSku, Product


async def list_cart(db: AsyncSession, user_id: int) -> list[CartItem]:
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id).order_by(CartItem.created_at.desc())
    )
    return list(result.scalars().all())


async def add_item(db: AsyncSession, user_id: int, sku_id: int, quantity: int) -> CartItem:
    # 验证 SKU 存在
    sku = await _get_sku(db, sku_id)
    product = await _get_product(db, sku.product_id)

    # 已存在的购物车项 → 累加
    existing = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.sku_id == sku_id)
    )
    item = existing.scalar_one_or_none()
    if item:
        item.quantity += quantity
        item.price = sku.price  # 更新为最新价格
        db.add(item)
        await db.flush()
        return item

    # 新建
    item = CartItem(
        user_id=user_id,
        product_id=sku.product_id,
        sku_id=sku_id,
        quantity=quantity,
        product_title=product.title,
        product_image=product.main_image,
        sku_spec=sku.spec_desc,
        price=sku.price,
    )
    db.add(item)
    await db.flush()
    return item


async def update_quantity(db: AsyncSession, user_id: int, sku_id: int, quantity: int) -> CartItem:
    item = await _get_cart_item(db, user_id, sku_id)
    if quantity <= 0:
        await db.delete(item)
        await db.flush()
        return None  # type: ignore
    item.quantity = quantity
    db.add(item)
    await db.flush()
    return item


async def toggle_select(db: AsyncSession, user_id: int, sku_id: int, is_selected: bool) -> CartItem:
    item = await _get_cart_item(db, user_id, sku_id)
    item.is_selected = is_selected
    db.add(item)
    await db.flush()
    return item


async def remove_item(db: AsyncSession, user_id: int, sku_id: int) -> None:
    item = await _get_cart_item(db, user_id, sku_id)
    await db.delete(item)
    await db.flush()


async def clear_selected(db: AsyncSession, user_id: int) -> int:
    """清空已勾选的购物车项，返回删除数量"""
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.is_selected == True)
    )
    items = result.scalars().all()
    for item in items:
        await db.delete(item)
    await db.flush()
    return len(items)


async def get_selected_amount(db: AsyncSession, user_id: int) -> float:
    """已勾选商品总价"""
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.is_selected == True)
    )
    items = result.scalars().all()
    return sum(item.price * item.quantity for item in items)


async def get_stock_for_items(db: AsyncSession, items: list[CartItem]) -> dict[int, int]:
    """批量查询 SKU 库存，返回 {sku_id: stock}"""
    sku_ids = list({item.sku_id for item in items})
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
