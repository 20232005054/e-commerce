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
