"""用户模块 Schemas"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator


# ---- Profile ----
class UserProfileUpdate(BaseModel):
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    gender: int = 0  # 0未知 1男 2女
    birthday: Optional[datetime] = None


class UserProfile(BaseModel):
    id: int
    username: str
    email: str
    phone: Optional[str] = None
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    gender: int
    role: str
    birthday: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ---- Address ----
class AddressCreate(BaseModel):
    receiver_name: str
    receiver_phone: str
    province: str
    city: str
    district: str
    detail: str
    address_tag: Optional[str] = None
    is_default: bool = False

    @field_validator("receiver_phone")
    @classmethod
    def phone_must_be_valid(cls, v: str) -> str:
        if len(v.strip()) < 7:
            raise ValueError("手机号格式不正确")
        return v.strip()


class AddressUpdate(BaseModel):
    receiver_name: Optional[str] = None
    receiver_phone: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    detail: Optional[str] = None
    address_tag: Optional[str] = None
    is_default: Optional[bool] = None


class AddressResponse(BaseModel):
    id: int
    receiver_name: str
    receiver_phone: str
    province: str
    city: str
    district: str
    detail: str
    address_tag: Optional[str] = None
    is_default: bool

    model_config = {"from_attributes": True}
