"""管理员业务逻辑：分类/品牌 CRUD"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, NotFound
from app.models.product import Brand, Category


# ---- Category ----
async def create_category(db: AsyncSession, data: dict) -> Category:
    # 计算 level 和 path
    level = 1
    path = None
    if data.get("parent_id"):
        result = await db.execute(select(Category).where(Category.id == data["parent_id"]))
        parent = result.scalar_one_or_none()
        if not parent:
            raise NotFound("父分类不存在")
        if parent.level >= 3:
            raise NotFound("分类层级最多 3 级")
        level = parent.level + 1
        path = f"{parent.path}/{parent.id}" if parent.path else str(parent.id)

    # slug 唯一检查
    existing = await db.execute(select(Category).where(Category.slug == data["slug"]))
    if existing.scalar_one_or_none():
        raise DuplicateEntry("分类 slug 已存在")

    cat = Category(
        parent_id=data.get("parent_id"), name=data["name"],
        slug=data["slug"], icon_url=data.get("icon_url"),
        sort_order=data.get("sort_order", 0),
        level=level, path=path,
    )
    db.add(cat)
    await db.flush()

    # 如果没有 path 且是根分类，设置 path
    if not path:
        cat.path = str(cat.id)
        db.add(cat)
        await db.flush()

    return cat


async def update_category(db: AsyncSession, cat_id: int, data: dict) -> Category:
    result = await db.execute(
        select(Category).where(Category.id == cat_id, Category.deleted_at.is_(None))
    )
    cat = result.scalar_one_or_none()
    if not cat:
        raise NotFound("分类不存在")

    # slug 唯一检查
    if data.get("slug") and data["slug"] != cat.slug:
        existing = await db.execute(select(Category).where(Category.slug == data["slug"]))
        if existing.scalar_one_or_none():
            raise DuplicateEntry("分类 slug 已存在")

    for k, v in data.items():
        if v is not None:
            setattr(cat, k, v)
    db.add(cat)
    await db.flush()
    return cat


async def delete_category(db: AsyncSession, cat_id: int) -> None:
    cat = await db.execute(
        select(Category).where(Category.id == cat_id, Category.deleted_at.is_(None))
    )
    cat = cat.scalar_one_or_none()
    if not cat:
        raise NotFound("分类不存在")
    cat.deleted_at = datetime.now(timezone.utc)
    db.add(cat)
    await db.flush()


# ---- Brand ----
async def create_brand(db: AsyncSession, data: dict) -> Brand:
    existing = await db.execute(select(Brand).where(Brand.name == data["name"]))
    if existing.scalar_one_or_none():
        raise DuplicateEntry("品牌已存在")

    brand = Brand(**data)
    db.add(brand)
    await db.flush()
    return brand


async def update_brand(db: AsyncSession, brand_id: int, data: dict) -> Brand:
    result = await db.execute(
        select(Brand).where(Brand.id == brand_id, Brand.deleted_at.is_(None))
    )
    brand = result.scalar_one_or_none()
    if not brand:
        raise NotFound("品牌不存在")

    if data.get("name") and data["name"] != brand.name:
        existing = await db.execute(select(Brand).where(Brand.name == data["name"]))
        if existing.scalar_one_or_none():
            raise DuplicateEntry("品牌名已存在")

    for k, v in data.items():
        if v is not None:
            setattr(brand, k, v)
    db.add(brand)
    await db.flush()
    return brand


async def delete_brand(db: AsyncSession, brand_id: int) -> None:
    result = await db.execute(
        select(Brand).where(Brand.id == brand_id, Brand.deleted_at.is_(None))
    )
    brand = result.scalar_one_or_none()
    if not brand:
        raise NotFound("品牌不存在")
    brand.deleted_at = datetime.now(timezone.utc)
    db.add(brand)
    await db.flush()
