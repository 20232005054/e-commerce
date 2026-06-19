"""评价 Schemas"""
from pydantic import BaseModel


class ReviewCreate(BaseModel):
    order_id: int
    sku_id: int
    rating: int  # 1-5
    content: str | None = None
    images: list[str] = []
    is_anonymous: bool = False


class ReviewResponse(BaseModel):
    id: int
    rating: int
    content: str | None = None
    images: list = []
    user_nickname: str | None = None
    user_avatar: str | None = None
    sku_spec: str | None = None
    reply_content: str | None = None
    created_at: str | None = None
