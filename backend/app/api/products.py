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
