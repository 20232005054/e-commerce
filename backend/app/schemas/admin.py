"""管理员 Schemas"""
from pydantic import BaseModel


# ---- Category ----
class CategoryCreate(BaseModel):
    parent_id: int | None = None
    name: str
    slug: str
    icon_url: str | None = None
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    parent_id: int | None = None
    name: str | None = None
    slug: str | None = None
    icon_url: str | None = None
    sort_order: int | None = None
    is_visible: bool | None = None


# ---- Brand ----
class BrandCreate(BaseModel):
    name: str
    logo_url: str | None = None
    description: str | None = None
    sort_order: int = 0


class BrandUpdate(BaseModel):
    name: str | None = None
    logo_url: str | None = None
    description: str | None = None
    sort_order: int | None = None
    is_visible: bool | None = None


# ---- Product ----
class SkuInput(BaseModel):
    spec_desc: str | None = None
    price: float
    original_price: float | None = None
    stock: int = 0
    image_url: str | None = None


class AttrInput(BaseModel):
    attr_name: str
    attr_value: str
    sort_order: int = 0


class ImageInput(BaseModel):
    image_url: str
    sort_order: int = 0


class ProductCreate(BaseModel):
    title: str
    subtitle: str | None = None
    spu_code: str | None = None
    category_id: int
    brand_id: int | None = None
    main_image: str | None = None
    description: str | None = None
    detail_html: str | None = None
    is_new: bool = False
    is_recommended: bool = False
    images: list[ImageInput] = []
    skus: list[SkuInput] = []
    attrs: list[AttrInput] = []


class ProductUpdate(BaseModel):
    title: str | None = None
    subtitle: str | None = None
    spu_code: str | None = None
    category_id: int | None = None
    brand_id: int | None = None
    main_image: str | None = None
    description: str | None = None
    detail_html: str | None = None
    is_new: bool | None = None
    is_recommended: bool | None = None
    images: list[ImageInput] | None = None
    skus: list[SkuInput] | None = None
    attrs: list[AttrInput] | None = None


# ---- Knowledge Base ----
class KnowledgeDocCreate(BaseModel):
    category_id: int | None = None
    title: str
    content: str
    source_type: str = "manual"


class KnowledgeDocUpdate(BaseModel):
    category_id: int | None = None
    title: str | None = None
    content: str | None = None
    status: str | None = None  # "draft" | "published" | "archived"
