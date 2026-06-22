"""管理员路由（全部需管理员权限）"""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy import func as _func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_admin_user
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
from app.schemas.admin import (
    BrandCreate, BrandUpdate, CategoryCreate, CategoryUpdate,
    KnowledgeDocCreate, KnowledgeDocUpdate,
    ProductCreate, ProductUpdate,
)
from app.schemas.common import APIResponse
from app.services import admin_service

router = APIRouter(prefix="/api/admin", tags=["管理后台"])


# ---- Category ----
@router.post("/categories")
async def create_category(
    req: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    cat = await admin_service.create_category(db, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": cat.id, "name": cat.name})


@router.put("/categories/{cat_id}")
async def update_category(
    cat_id: int,
    req: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    cat = await admin_service.update_category(db, cat_id, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": cat.id, "name": cat.name})


@router.delete("/categories/{cat_id}")
async def delete_category(
    cat_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    await admin_service.delete_category(db, cat_id)
    return APIResponse(message="已删除")


# ---- Brand ----
@router.post("/brands")
async def create_brand(
    req: BrandCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    brand = await admin_service.create_brand(db, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": brand.id, "name": brand.name})


@router.put("/brands/{brand_id}")
async def update_brand(
    brand_id: int,
    req: BrandUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    brand = await admin_service.update_brand(db, brand_id, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": brand.id, "name": brand.name})


@router.delete("/brands/{brand_id}")
async def delete_brand(
    brand_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    await admin_service.delete_brand(db, brand_id)
    return APIResponse(message="已删除")


# ---- Product ----
@router.post("/products")
async def create_product(
    req: ProductCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    product = await admin_service.create_product(db, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": product.id, "title": product.title})


@router.put("/products/{product_id}")
async def update_product(
    product_id: int,
    req: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    product = await admin_service.update_product(db, product_id, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": product.id, "title": product.title})


@router.delete("/products/{product_id}")
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    await admin_service.delete_product(db, product_id)
    return APIResponse(message="已删除")


@router.put("/products/{product_id}/on-sale")
async def toggle_on_sale(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    product = await admin_service.toggle_on_sale(db, product_id)
    return APIResponse(data={"is_on_sale": product.is_on_sale})


# ---- Order ----
@router.get("/orders")
async def list_all_orders(
    status: str = Query(""),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    items, total = await admin_service.list_all_orders(db, status, page, page_size)
    return APIResponse(data={"items": items, "total": total, "page": page, "page_size": page_size})


@router.put("/orders/{order_id}/ship")
async def ship_order(
    order_id: int,
    carrier: str = Query(""),
    tracking_no: str = Query(""),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    result = await admin_service.ship_order(db, order_id, carrier, tracking_no)
    return APIResponse(data=result, message="已发货")


@router.put("/orders/{order_id}/refund")
async def refund_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    result = await admin_service.refund_order(db, order_id)
    return APIResponse(data=result, message="已退款")


@router.put("/orders/{order_id}/complete-return")
async def complete_return_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """管理员确认退货 — returning → returned + 恢复库存 + 退款"""
    from app.services import order_service
    await order_service.complete_return(db, order_id)
    return APIResponse(message="已确认退货，库存已恢复")


# ---- Knowledge ----
@router.post("/knowledge/documents")
async def create_knowledge_doc(
    req: KnowledgeDocCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    doc = await admin_service.create_knowledge_doc(db, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": doc.id, "title": doc.title})


@router.put("/knowledge/documents/{doc_id}")
async def update_knowledge_doc(
    doc_id: int,
    req: KnowledgeDocUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    doc = await admin_service.update_knowledge_doc(db, doc_id, req.model_dump(exclude_unset=True))
    return APIResponse(data={"id": doc.id, "title": doc.title})


@router.delete("/knowledge/documents/{doc_id}")
async def delete_knowledge_doc(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    await admin_service.delete_knowledge_doc(db, doc_id)
    return APIResponse(message="已删除")


@router.post("/knowledge/documents/{doc_id}/reindex")
async def reindex_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    result = await admin_service.reindex_document(db, doc_id)
    return APIResponse(data=result, message=f"已生成 {result['chunk_count']} 个分块")


@router.get("/knowledge/documents")
async def list_knowledge_docs(
    keyword: str = Query(""),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """知识文档列表"""
    items, total = await admin_service.list_knowledge_docs(db, keyword, page, page_size)
    return APIResponse(data={"items": items, "total": total, "page": page, "page_size": page_size})


@router.get("/knowledge/documents/{doc_id}")
async def get_knowledge_doc(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """文档详情（含分块列表）"""
    detail = await admin_service.get_knowledge_doc_detail(db, doc_id)
    return APIResponse(data=detail)


# ---- Upload ----
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


@router.post("/upload/image")
async def upload_image(
    file: UploadFile = File(...),
    admin: User = Depends(get_admin_user),
):
    """上传图片，返回可访问的 URL"""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        return APIResponse(code=40000, message="仅支持 JPG/PNG/GIF/WebP 图片")

    ext = (file.filename or "image.jpg").rsplit(".", 1)[-1].lower()
    if ext not in ("jpg", "jpeg", "png", "gif", "webp"):
        ext = "jpg"

    name = f"{uuid.uuid4().hex}.{ext}"
    img_dir = UPLOAD_DIR / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    filepath = img_dir / name

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    return APIResponse(data={
        "url": f"/static/images/{name}",
        "size": len(content),
    })


@router.post("/knowledge/documents/upload")
async def upload_knowledge_doc(
    file: UploadFile = File(...),
    category_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """上传文档（txt/md），自动读取内容并创建知识文档"""
    fn = (file.filename or "doc.txt").lower()
    if not (fn.endswith(".txt") or fn.endswith(".md")):
        return APIResponse(code=40000, message="仅支持 .txt / .md 文件")

    content = (await file.read()).decode("utf-8")
    title = (file.filename or "未命名").rsplit(".", 1)[0]

    doc = await admin_service.create_knowledge_doc(db, {
        "category_id": category_id,
        "title": title,
        "content": content,
    })

    return APIResponse(data={
        "id": doc.id,
        "title": doc.title,
        "char_count": len(content),
    }, message="上传成功，请调用 reindex 生成向量")


# ---- 转人工会话 ----

@router.get("/chat/transferred")
async def list_transferred_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """管理员查看所有转人工会话"""
    # 总数
    cnt_r = await db.execute(
        select(_func.count()).select_from(ChatSession).where(
            ChatSession.status == "transferred"
        )
    )
    total = cnt_r.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(
        select(ChatSession).where(ChatSession.status == "transferred")
        .order_by(ChatSession.updated_at.desc())
        .offset(offset).limit(page_size)
    )
    sessions = result.scalars().all()

    return APIResponse(data={
        "items": [{
            "id": str(s.id), "user_id": s.user_id, "title": s.title,
            "message_count": s.message_count, "created_at": str(s.created_at),
            "updated_at": str(s.updated_at),
        } for s in sessions],
        "total": total, "page": page, "page_size": page_size,
    })


@router.get("/chat/sessions/{session_id}")
async def admin_view_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """管理员查看转人工会话的完整对话历史"""
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        return APIResponse(code=40400, message="会话不存在")

    msgs_result = await db.execute(
        select(ChatMessage).where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
    )
    messages = msgs_result.scalars().all()

    return APIResponse(data={
        "id": str(session.id), "user_id": session.user_id,
        "title": session.title, "status": session.status,
        "messages": [{
            "id": m.id, "role": m.role, "content": m.content,
            "agent_name": m.agent_name, "intent": m.intent,
            "created_at": str(m.created_at),
        } for m in messages],
    })
