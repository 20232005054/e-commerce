"""优惠券 Schemas"""
from datetime import datetime
from pydantic import BaseModel


class CouponResponse(BaseModel):
    id: int
    name: str
    coupon_type: str  # "fixed" | "percent"
    threshold_amount: float | None = None
    discount_value: float
    total_count: int | None = None
    used_count: int
    start_at: str
    end_at: str
    status: str

    model_config = {"from_attributes": True}


class UserCouponResponse(BaseModel):
    id: int
    coupon_id: int
    coupon_name: str
    coupon_type: str
    threshold_amount: float | None = None
    discount_value: float
    status: str  # "unused" | "used" | "expired"
    used_at: str | None = None
    created_at: str
