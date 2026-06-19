"""购物车 Schemas"""
from pydantic import BaseModel


class CartAddRequest(BaseModel):
    sku_id: int
    quantity: int = 1


class CartUpdateQuantity(BaseModel):
    quantity: int


class CartSelectToggle(BaseModel):
    is_selected: bool


class CartItemResponse(BaseModel):
    id: int
    sku_id: int
    product_id: int
    product_title: str
    product_image: str | None = None
    sku_spec: str | None = None
    price: float
    quantity: int
    is_selected: bool
    stock: int = 0  # 实时库存

    model_config = {"from_attributes": True}
