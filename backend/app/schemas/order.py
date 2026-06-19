"""订单 Schemas"""
from datetime import datetime

from pydantic import BaseModel


class OrderCreateRequest(BaseModel):
    address_id: int
    cart_item_ids: list[int]  # 要结算的购物车项
    coupon_id: int | None = None
    user_remark: str | None = None


class OrderListItem(BaseModel):
    id: int
    order_no: str
    status: str
    total_amount: float
    pay_amount: float
    receiver_name: str
    item_count: int
    created_at: datetime


class OrderItemResponse(BaseModel):
    product_title: str
    product_image: str | None = None
    sku_spec: str | None = None
    unit_price: float
    quantity: int
    total_price: float


class PaymentBrief(BaseModel):
    pay_no: str | None = None
    pay_method: str
    pay_amount: float
    status: str
    paid_at: datetime | None = None


class StatusLogResponse(BaseModel):
    from_status: str | None = None
    to_status: str
    remark: str | None = None
    created_at: datetime


class OrderDetail(BaseModel):
    id: int
    order_no: str
    status: str
    receiver_name: str
    receiver_phone: str
    receiver_address: str
    total_amount: float
    discount_amount: float
    freight_amount: float
    pay_amount: float
    user_remark: str | None = None
    created_at: datetime
    paid_at: datetime | None = None
    shipped_at: datetime | None = None
    received_at: datetime | None = None
    items: list[OrderItemResponse] = []
    payment: PaymentBrief | None = None
    status_logs: list[StatusLogResponse] = []
