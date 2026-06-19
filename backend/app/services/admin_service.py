"""管理员业务逻辑：分类/品牌/商品 CRUD"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, NotFound
from app.models.product import (
    Brand, Category, Product, ProductAttr, ProductImage, ProductSku,
)


# ---- Category ----
async def create_category(db: AsyncSession, data: dict) -> Category:
    level = 1; path = None
    if data.get("parent_id"):
        p = await db.execute(select(Category).where(Category.id == data["parent_id"]))
        parent = p.scalar_one_or_none()
        if not parent: raise NotFound("父分类不存在")
        if parent.level >= 3: raise NotFound("最多3级")
        level = parent.level + 1
        path = f"{parent.path}/{parent.id}" if parent.path else str(parent.id)

    existing = await db.execute(select(Category).where(Category.slug == data["slug"]))
    if existing.scalar_one_or_none(): raise DuplicateEntry("slug 已存在")

    cat = Category(parent_id=data.get("parent_id"), name=data["name"],
                   slug=data["slug"], icon_url=data.get("icon_url"),
                   sort_order=data.get("sort_order", 0), level=level, path=path)
    db.add(cat); await db.flush()
    if not path:
        cat.path = str(cat.id); db.add(cat); await db.flush()
    return cat


async def update_category(db: AsyncSession, cat_id: int, data: dict) -> Category:
    cat = await _get_cat(db, cat_id)
    if data.get("slug") and data["slug"] != cat.slug:
        e = await db.execute(select(Category).where(Category.slug == data["slug"]))
        if e.scalar_one_or_none(): raise DuplicateEntry("slug 已存在")
    for k, v in data.items():
        if v is not None: setattr(cat, k, v)
    db.add(cat); await db.flush(); return cat


async def delete_category(db: AsyncSession, cat_id: int) -> None:
    cat = await _get_cat(db, cat_id)
    cat.deleted_at = datetime.now(timezone.utc); db.add(cat); await db.flush()


async def _get_cat(db: AsyncSession, cat_id: int) -> Category:
    r = await db.execute(select(Category).where(Category.id == cat_id, Category.deleted_at.is_(None)))
    c = r.scalar_one_or_none()
    if not c: raise NotFound("分类不存在")
    return c


# ---- Brand ----
async def create_brand(db: AsyncSession, data: dict) -> Brand:
    e = await db.execute(select(Brand).where(Brand.name == data["name"]))
    if e.scalar_one_or_none(): raise DuplicateEntry("品牌已存在")
    b = Brand(**data); db.add(b); await db.flush(); return b


async def update_brand(db: AsyncSession, bid: int, data: dict) -> Brand:
    b = await _get_brand(db, bid)
    if data.get("name") and data["name"] != b.name:
        e = await db.execute(select(Brand).where(Brand.name == data["name"]))
        if e.scalar_one_or_none(): raise DuplicateEntry("品牌名已存在")
    for k, v in data.items():
        if v is not None: setattr(b, k, v)
    db.add(b); await db.flush(); return b


async def delete_brand(db: AsyncSession, bid: int) -> None:
    b = await _get_brand(db, bid)
    b.deleted_at = datetime.now(timezone.utc); db.add(b); await db.flush()


async def _get_brand(db: AsyncSession, bid: int) -> Brand:
    r = await db.execute(select(Brand).where(Brand.id == bid, Brand.deleted_at.is_(None)))
    b = r.scalar_one_or_none()
    if not b: raise NotFound("品牌不存在")
    return b


# ---- Product ----
async def create_product(db: AsyncSession, data: dict) -> Product:
    # 验证分类和品牌
    cat_result = await db.execute(
        select(Category).where(Category.id == data["category_id"], Category.deleted_at.is_(None))
    )
    cat = cat_result.scalar_one_or_none()
    if not cat: raise NotFound("分类不存在")

    brand_name = None
    if data.get("brand_id"):
        br = await db.execute(select(Brand).where(Brand.id == data["brand_id"], Brand.deleted_at.is_(None)))
        brand = br.scalar_one_or_none()
        if not brand: raise NotFound("品牌不存在")
        brand_name = brand.name

    # 创建商品主记录
    skus = data.pop("skus", [])
    images = data.pop("images", [])
    attrs = data.pop("attrs", [])

    product = Product(
        **data,
        category_name=cat.name,
        brand_name=brand_name,
        min_price=min(s["price"] for s in skus) if skus else 0,
        max_price=max(s["price"] for s in skus) if skus else 0,
    )
    db.add(product)
    await db.flush()

    # 创建 SKUs
    for s in skus:
        db.add(ProductSku(product_id=product.id, **s))

    # 创建 images
    for img in images:
        db.add(ProductImage(product_id=product.id, **img))

    # 创建 attrs
    for attr in attrs:
        db.add(ProductAttr(product_id=product.id, **attr))

    await db.flush()
    return product


async def update_product(db: AsyncSession, product_id: int, data: dict) -> Product:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product: raise NotFound("商品不存在")

    # 更新分类/品牌名称
    if data.get("category_id"):
        cat_r = await db.execute(select(Category).where(Category.id == data["category_id"]))
        cat = cat_r.scalar_one_or_none()
        if cat: data["category_name"] = cat.name
    if data.get("brand_id"):
        br_r = await db.execute(select(Brand).where(Brand.id == data["brand_id"]))
        br = br_r.scalar_one_or_none()
        if br: data["brand_name"] = br.name

    # 嵌套数据：images/attrs 先删后插，SKUs 软删旧 + 插入新
    skus_data = data.pop("skus", None)
    images_data = data.pop("images", None)
    attrs_data = data.pop("attrs", None)

    # 更新主记录
    for k, v in data.items():
        if v is not None: setattr(product, k, v)

    db.add(product)
    await db.flush()

    # 更新 images（直接删旧插新，无外键依赖）
    if images_data is not None:
        img_result = await db.execute(
            select(ProductImage).where(ProductImage.product_id == product_id)
        )
        for img in img_result.scalars().all():
            await db.delete(img)
        for img in images_data:
            db.add(ProductImage(product_id=product_id, **img))

    # 更新 attrs（直接删旧插新，无外键依赖）
    if attrs_data is not None:
        attr_result = await db.execute(
            select(ProductAttr).where(ProductAttr.product_id == product_id)
        )
        for attr in attr_result.scalars().all():
            await db.delete(attr)
        for attr in attrs_data:
            db.add(ProductAttr(product_id=product_id, **attr))

    # 更新 SKUs（软删旧的，插入新的）
    if skus_data is not None:
        sku_result = await db.execute(
            select(ProductSku).where(
                ProductSku.product_id == product_id, ProductSku.deleted_at.is_(None)
            )
        )
        now = datetime.now(timezone.utc)
        for sku in sku_result.scalars().all():
            sku.deleted_at = now
            db.add(sku)
        for s in skus_data:
            db.add(ProductSku(product_id=product_id, **s))

    # 重算价格区间
    new_sku_result = await db.execute(
        select(ProductSku).where(
            ProductSku.product_id == product_id, ProductSku.deleted_at.is_(None)
        )
    )
    new_skus = new_sku_result.scalars().all()
    if new_skus:
        product.min_price = min(s.price for s in new_skus)
        product.max_price = max(s.price for s in new_skus)
    db.add(product)
    await db.flush()
    return product


async def delete_product(db: AsyncSession, product_id: int) -> None:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product: raise NotFound("商品不存在")
    product.deleted_at = datetime.now(timezone.utc)
    db.add(product)
    await db.flush()


async def toggle_on_sale(db: AsyncSession, product_id: int) -> Product:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product: raise NotFound("商品不存在")
    product.is_on_sale = not product.is_on_sale
    db.add(product)
    await db.flush()
    return product
