"""商品业务逻辑"""
from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import (
    Brand, Category, Product, ProductAttr, ProductImage, ProductSku,
)
from app.schemas.product import ProductQuery


# ---- Category ----
async def get_category_tree(db: AsyncSession) -> list[dict]:
    """返回三级分类树"""
    result = await db.execute(
        select(Category)
        .where(Category.deleted_at.is_(None), Category.is_visible == True)
        .order_by(Category.level, Category.sort_order)
    )
    categories = result.scalars().all()
    return _build_tree(categories)


def _build_tree(categories: list[Category]) -> list[dict]:
    cat_map: dict[int, dict] = {}
    roots: list[dict] = []

    for c in categories:
        node = {
            "id": c.id, "parent_id": c.parent_id, "name": c.name,
            "slug": c.slug, "level": c.level, "icon_url": c.icon_url,
            "children": [],
        }
        cat_map[c.id] = node
        if c.parent_id and c.parent_id in cat_map:
            cat_map[c.parent_id]["children"].append(node)
        else:
            roots.append(node)

    return roots


# ---- Brands ----
async def list_brands(db: AsyncSession) -> list[Brand]:
    result = await db.execute(
        select(Brand)
        .where(Brand.deleted_at.is_(None), Brand.is_visible == True)
        .order_by(Brand.sort_order)
    )
    return list(result.scalars().all())


# ---- Products ----
async def list_products(db: AsyncSession, q: ProductQuery) -> tuple[list[Product], int]:
    """商品列表（搜索/筛选/排序/分页）"""
    conditions = [Product.deleted_at.is_(None), Product.is_on_sale == True]

    if q.keyword:
        conditions.append(
            func.to_tsvector("simple", Product.title).match(q.keyword) |
            Product.title.ilike(f"%{q.keyword}%")
        )
    if q.category:
        # 通过 slug 查分类 → 用 category_id 匹配（含子分类）
        cat_r = await db.execute(
            select(Category).where(Category.slug == q.category, Category.deleted_at.is_(None))
        )
        cat = cat_r.scalar_one_or_none()
        if cat:
            # 获取该分类及其所有子分类的 ID
            sub_ids_r = await db.execute(
                select(Category.id).where(
                    Category.deleted_at.is_(None),
                    Category.path.like(f"{cat.path}%"),
                )
            )
            cat_ids = [cat.id] + [row[0] for row in sub_ids_r.all()]
            conditions.append(Product.category_id.in_(cat_ids))
    if q.brand_id:
        conditions.append(Product.brand_id == q.brand_id)
    if q.min_price is not None:
        conditions.append(Product.min_price >= q.min_price)
    if q.max_price is not None:
        conditions.append(Product.max_price <= q.max_price)
    if q.is_new is not None:
        conditions.append(Product.is_new == q.is_new)

    # 排序
    sort_map = {
        "sales_count": Product.sales_count,
        "min_price": Product.min_price,
        "avg_rating": Product.avg_rating,
        "created_at": Product.created_at,
    }
    sort_col = sort_map.get(q.sort, Product.created_at)
    order_fn = desc if q.order == "desc" else asc

    # 查询总数
    count_result = await db.execute(select(func.count()).select_from(Product).where(*conditions))
    total = count_result.scalar() or 0

    # 查询分页数据
    offset = (q.page - 1) * q.page_size
    result = await db.execute(
        select(Product)
        .where(*conditions)
        .order_by(order_fn(sort_col))
        .offset(offset)
        .limit(q.page_size)
    )
    products = list(result.scalars().all())

    return products, total


async def get_product_detail(db: AsyncSession, product_id: int) -> dict:
    """商品详情（含 images/skus/attrs）"""
    from app.core.exceptions import NotFound

    # 商品主记录
    result = await db.execute(
        select(Product).where(
            Product.id == product_id,
            Product.deleted_at.is_(None),
        )
    )
    product = result.scalar_one_or_none()
    if not product:
        raise NotFound("商品不存在")

    # 轮播图
    images_result = await db.execute(
        select(ProductImage).where(ProductImage.product_id == product_id).order_by(ProductImage.sort_order)
    )
    images = list(images_result.scalars().all())

    # SKU
    skus_result = await db.execute(
        select(ProductSku).where(
            ProductSku.product_id == product_id,
            ProductSku.deleted_at.is_(None),
        )
    )
    skus = list(skus_result.scalars().all())

    # 属性
    attrs_result = await db.execute(
        select(ProductAttr).where(ProductAttr.product_id == product_id).order_by(ProductAttr.sort_order)
    )
    attrs = list(attrs_result.scalars().all())

    return {
        "product": product,
        "images": images,
        "skus": skus,
        "attrs": attrs,
    }
