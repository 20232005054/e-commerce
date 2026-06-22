"""商品域 Schemas"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# ---- Category ----
class CategoryResponse(BaseModel):
    id: int
    parent_id: Optional[int] = None
    name: str
    slug: str
    level: int
    icon_url: Optional[str] = None
    children: list["CategoryResponse"] = []

    model_config = {"from_attributes": True}


# ---- Brand ----
class BrandResponse(BaseModel):
    id: int
    name: str
    logo_url: Optional[str] = None
    description: Optional[str] = None

    model_config = {"from_attributes": True}


# ---- Product List Item ----
class ProductListItem(BaseModel):
    id: int
    title: str
    subtitle: Optional[str] = None
    main_image: Optional[str] = None
    min_price: float
    max_price: float
    category_id: int = 0
    category_name: str
    brand_id: Optional[int] = None
    brand_name: Optional[str] = None
    sales_count: int
    avg_rating: float
    is_new: bool = False

    model_config = {"from_attributes": True}


# ---- Product Detail ----
class SkuResponse(BaseModel):
    id: int
    sku_code: Optional[str] = None
    spec_desc: Optional[str] = None
    price: float
    original_price: Optional[float] = None
    stock: int
    image_url: Optional[str] = None

    model_config = {"from_attributes": True}


class AttrResponse(BaseModel):
    attr_name: str
    attr_value: str

    model_config = {"from_attributes": True}


class ImageResponse(BaseModel):
    id: int
    image_url: str
    sort_order: int

    model_config = {"from_attributes": True}


class ProductDetail(BaseModel):
    id: int
    title: str
    subtitle: Optional[str] = None
    category_id: int
    category_name: str
    brand_id: Optional[int] = None
    brand_name: Optional[str] = None
    min_price: float
    max_price: float
    main_image: Optional[str] = None
    description: Optional[str] = None
    detail_html: Optional[str] = None
    sales_count: int
    review_count: int
    avg_rating: float
    images: list[ImageResponse] = []
    skus: list[SkuResponse] = []
    attrs: list[AttrResponse] = []
    is_favorited: bool = False

    model_config = {"from_attributes": True}


# ---- Product List Query Params ----
class ProductQuery:
    def __init__(
        self,
        keyword: str = "",
        category: str = "",
        brand_id: int | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        is_new: bool | None = None,
        sort: str = "created_at",  # sales_count / min_price / avg_rating / created_at
        order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ):
        self.keyword = keyword
        self.category = category
        self.brand_id = brand_id
        self.min_price = min_price
        self.max_price = max_price
        self.is_new = is_new
        self.sort = sort
        self.order = order
        self.page = max(1, page)
        self.page_size = min(max(page_size, 1), 100)
