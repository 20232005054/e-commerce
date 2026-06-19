"""收藏 Schemas"""
from datetime import datetime

from pydantic import BaseModel


class FavoriteCreate(BaseModel):
    product_id: int


class FavoriteItem(BaseModel):
    id: int
    product_id: int
    product_title: str
    product_image: str | None = None
    min_price: float
    created_at: datetime
