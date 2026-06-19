"""支付 Schemas"""
from pydantic import BaseModel


class PayRequest(BaseModel):
    pay_method: str = "mock"  # "mock" | "alipay" | "wechat"
