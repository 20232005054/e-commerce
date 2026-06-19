"""购物车路由（全部需登录）"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.cart import CartAddRequest, CartSelectToggle, CartUpdateQuantity
from app.schemas.common import APIResponse
from app.services import cart_service

router = APIRouter(prefix="/api/cart", tags=["购物车"])


@router.get("")
async def list_cart(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items = await cart_service.list_cart(db, user.id)
    stocks = await cart_service.get_stock_for_items(db, items)

    result = []
    for item in items:
        d = {
            "id": item.id, "sku_id": item.sku_id, "product_id": item.product_id,
            "product_title": item.product_title, "product_image": item.product_image,
            "sku_spec": item.sku_spec, "price": item.price,
            "quantity": item.quantity, "is_selected": item.is_selected,
            "stock": stocks.get(item.sku_id, 0),
        }
        result.append(d)

    selected_amount = await cart_service.get_selected_amount(db, user.id)
    return APIResponse(data={
        "items": result,
        "total_count": sum(i.quantity for i in items),
        "selected_amount": selected_amount,
    })


@router.post("/items")
async def add_item(
    req: CartAddRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = await cart_service.add_item(db, user.id, req.sku_id, req.quantity)
    return APIResponse(data={"id": item.id, "sku_id": item.sku_id}, message="已加入购物车")


@router.put("/items/{sku_id}")
async def update_quantity(
    sku_id: int,
    req: CartUpdateQuantity,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = await cart_service.update_quantity(db, user.id, sku_id, req.quantity)
    if item is None:
        return APIResponse(message="已移除")
    return APIResponse(data={"quantity": item.quantity})


@router.put("/items/{sku_id}/select")
async def toggle_select(
    sku_id: int,
    req: CartSelectToggle,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = await cart_service.toggle_select(db, user.id, sku_id, req.is_selected)
    return APIResponse(data={"is_selected": item.is_selected})


@router.delete("/items/{sku_id}")
async def remove_item(
    sku_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await cart_service.remove_item(db, user.id, sku_id)
    return APIResponse(message="已移除")


@router.delete("/items")
async def clear_selected(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    count = await cart_service.clear_selected(db, user.id)
    return APIResponse(message=f"已清空 {count} 件商品")
