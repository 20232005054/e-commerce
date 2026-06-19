"""导入所有模型 — 确保 mapper 注册到 Base.metadata"""
from app.models.base import Base
from app.models.user import User, UserAddress
from app.models.product import (
    Category, Brand, Product, ProductImage,
    ProductSku, ProductAttr, ProductReview,
)
from app.models.favorite import UserFavorite
from app.models.cart import CartItem
from app.models.order import Order, OrderItem, OrderStatusLog
from app.models.payment import Payment, Shipment
from app.models.coupon import Coupon, UserCoupon
from app.models.knowledge import (
    KnowledgeCategory, KnowledgeDocument,
    KnowledgeChunk, KnowledgeRetrievalLog,
)
from app.models.chat import ChatSession, ChatMessage, AgentExecutionLog
from app.models.system import SystemLog

__all__ = [
    "Base",
    "User", "UserAddress",
    "Category", "Brand", "Product", "ProductImage",
    "ProductSku", "ProductAttr", "ProductReview",
    "UserFavorite",
    "CartItem",
    "Order", "OrderItem", "OrderStatusLog",
    "Payment", "Shipment",
    "Coupon", "UserCoupon",
    "KnowledgeCategory", "KnowledgeDocument",
    "KnowledgeChunk", "KnowledgeRetrievalLog",
    "ChatSession", "ChatMessage", "AgentExecutionLog",
    "SystemLog",
]
