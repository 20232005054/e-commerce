"""商品路由（分类/品牌/商品列表/商品详情，全部公开）"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.common import APIResponse
from app.schemas.product import (
    BrandResponse, CategoryResponse, ProductDetail, ProductListItem, ProductQuery,
)
from app.services import product_service

router = APIRouter(prefix="/api", tags=["商品"])


# ---- Category ----
@router.get("/categories")
async def get_categories(db: AsyncSession = Depends(get_db)):
    """全部分类（树形结构）"""
    tree = await product_service.get_category_tree(db)
    return APIResponse(data=tree)


@router.get("/categories/{slug}")
async def get_category_by_slug(slug: str, db: AsyncSession = Depends(get_db)):
    """分类详情 + 推荐商品"""
    from sqlalchemy import select
    from app.models.product import Category
    result = await db.execute(
        select(Category).where(Category.slug == slug, Category.deleted_at.is_(None))
    )
    cat = result.scalar_one_or_none()
    if not cat:
        return APIResponse(code=40400, message="分类不存在")

    # 获取该类下的商品
    q = ProductQuery(category=cat.name, page_size=10)
    products, total = await product_service.list_products(db, q)

    return APIResponse(data={
        "id": cat.id, "name": cat.name, "slug": cat.slug,
        "level": cat.level, "parent_id": cat.parent_id,
        "icon_url": cat.icon_url,
        "products": [ProductListItem.model_validate(p).model_dump() for p in products],
        "total": total,
    })


# ---- Brand ----
@router.get("/brands")
async def get_brands(db: AsyncSession = Depends(get_db)):
    brands = await product_service.list_brands(db)
    return APIResponse(data=[BrandResponse.model_validate(b).model_dump() for b in brands])


# ---- Products ----
@router.get("/products")
async def list_products(
    keyword: str = Query(""),
    category: str = Query(""),
    brand_id: int | None = Query(None),
    min_price: float | None = Query(None),
    max_price: float | None = Query(None),
    is_new: bool | None = Query(None),
    sort: str = Query("created_at"),
    order: str = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    q = ProductQuery(
        keyword=keyword, category=category, brand_id=brand_id,
        min_price=min_price, max_price=max_price, is_new=is_new,
        sort=sort, order=order, page=page, page_size=page_size,
    )
    products, total = await product_service.list_products(db, q)
    items = [ProductListItem.model_validate(p).model_dump() for p in products]
    return APIResponse(data={"items": items, "total": total, "page": page, "page_size": page_size})


@router.get("/products/hot")
async def get_hot_products(
    page_size: int = Query(10, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
):
    """热销商品 Top N（按销量降序）"""
    q = ProductQuery(sort="sales_count", order="desc", page=1, page_size=page_size)
    products, _ = await product_service.list_products(db, q)
    items = [ProductListItem.model_validate(p).model_dump() for p in products]
    return APIResponse(data=items)


@router.get("/products/new")
async def get_new_products(
    page_size: int = Query(10, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
):
    """新品推荐"""
    q = ProductQuery(is_new=True, sort="created_at", order="desc", page=1, page_size=page_size)
    products, _ = await product_service.list_products(db, q)
    items = [ProductListItem.model_validate(p).model_dump() for p in products]
    return APIResponse(data=items)


@router.get("/products/{product_id}")
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    """商品详情"""
    data = await product_service.get_product_detail(db, product_id)
    detail = ProductDetail(
        **{k: v for k, v in data["product"].__dict__.items() if not k.startswith("_")},
        images=[{"id": img.id, "image_url": img.image_url, "sort_order": img.sort_order} for img in data["images"]],
        skus=[{"id": s.id, "sku_code": s.sku_code, "spec_desc": s.spec_desc,
               "price": s.price, "original_price": s.original_price,
               "stock": s.stock, "image_url": s.image_url} for s in data["skus"]],
        attrs=[{"attr_name": a.attr_name, "attr_value": a.attr_value} for a in data["attrs"]],
    )
    return APIResponse(data=detail.model_dump())
