"""管理员业务逻辑：分类/品牌/商品 CRUD"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, NotFound
from app.models.product import (
    Brand, Category, Product, ProductAttr, ProductImage, ProductSku,
)


# ---- Category ----
async def create_category(db: AsyncSession, data: dict) -> Category:
    level = 1; path = None
    if data.get("parent_id"):
        p = await db.execute(select(Category).where(Category.id == data["parent_id"]))
        parent = p.scalar_one_or_none()
        if not parent: raise NotFound("父分类不存在")
        if parent.level >= 3: raise NotFound("最多3级")
        level = parent.level + 1
        path = f"{parent.path}/{parent.id}" if parent.path else str(parent.id)

    existing = await db.execute(select(Category).where(Category.slug == data["slug"]))
    if existing.scalar_one_or_none(): raise DuplicateEntry("slug 已存在")

    cat = Category(parent_id=data.get("parent_id"), name=data["name"],
                   slug=data["slug"], icon_url=data.get("icon_url"),
                   sort_order=data.get("sort_order", 0), level=level, path=path)
    db.add(cat); await db.flush()
    if not path:
        cat.path = str(cat.id); db.add(cat); await db.flush()
    return cat


async def update_category(db: AsyncSession, cat_id: int, data: dict) -> Category:
    cat = await _get_cat(db, cat_id)
    if data.get("slug") and data["slug"] != cat.slug:
        e = await db.execute(select(Category).where(Category.slug == data["slug"]))
        if e.scalar_one_or_none(): raise DuplicateEntry("slug 已存在")
    for k, v in data.items():
        if v is not None: setattr(cat, k, v)
    db.add(cat); await db.flush(); return cat


async def delete_category(db: AsyncSession, cat_id: int) -> None:
    cat = await _get_cat(db, cat_id)
    cat.deleted_at = datetime.now(timezone.utc); db.add(cat); await db.flush()


async def _get_cat(db: AsyncSession, cat_id: int) -> Category:
    r = await db.execute(select(Category).where(Category.id == cat_id, Category.deleted_at.is_(None)))
    c = r.scalar_one_or_none()
    if not c: raise NotFound("分类不存在")
    return c


# ---- Brand ----
async def create_brand(db: AsyncSession, data: dict) -> Brand:
    e = await db.execute(select(Brand).where(Brand.name == data["name"]))
    if e.scalar_one_or_none(): raise DuplicateEntry("品牌已存在")
    b = Brand(**data); db.add(b); await db.flush(); return b


async def update_brand(db: AsyncSession, bid: int, data: dict) -> Brand:
    b = await _get_brand(db, bid)
    if data.get("name") and data["name"] != b.name:
        e = await db.execute(select(Brand).where(Brand.name == data["name"]))
        if e.scalar_one_or_none(): raise DuplicateEntry("品牌名已存在")
    for k, v in data.items():
        if v is not None: setattr(b, k, v)
    db.add(b); await db.flush(); return b


async def delete_brand(db: AsyncSession, bid: int) -> None:
    b = await _get_brand(db, bid)
    b.deleted_at = datetime.now(timezone.utc); db.add(b); await db.flush()


async def _get_brand(db: AsyncSession, bid: int) -> Brand:
    r = await db.execute(select(Brand).where(Brand.id == bid, Brand.deleted_at.is_(None)))
    b = r.scalar_one_or_none()
    if not b: raise NotFound("品牌不存在")
    return b


# ---- Product ----
async def create_product(db: AsyncSession, data: dict) -> Product:
    # 验证分类和品牌
    cat_result = await db.execute(
        select(Category).where(Category.id == data["category_id"], Category.deleted_at.is_(None))
    )
    cat = cat_result.scalar_one_or_none()
    if not cat: raise NotFound("分类不存在")

    brand_name = None
    if data.get("brand_id"):
        br = await db.execute(select(Brand).where(Brand.id == data["brand_id"], Brand.deleted_at.is_(None)))
        brand = br.scalar_one_or_none()
        if not brand: raise NotFound("品牌不存在")
        brand_name = brand.name

    # 创建商品主记录
    skus = data.pop("skus", [])
    images = data.pop("images", [])
    attrs = data.pop("attrs", [])

    product = Product(
        **data,
        category_name=cat.name,
        brand_name=brand_name,
        min_price=min(s["price"] for s in skus) if skus else 0,
        max_price=max(s["price"] for s in skus) if skus else 0,
    )
    db.add(product)
    await db.flush()

    # 创建 SKUs
    for s in skus:
        db.add(ProductSku(product_id=product.id, **s))

    # 创建 images
    for img in images:
        db.add(ProductImage(product_id=product.id, **img))

    # 创建 attrs
    for attr in attrs:
        db.add(ProductAttr(product_id=product.id, **attr))

    await db.flush()
    return product


async def update_product(db: AsyncSession, product_id: int, data: dict) -> Product:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product: raise NotFound("商品不存在")

    # 更新分类/品牌名称
    if data.get("category_id"):
        cat_r = await db.execute(select(Category).where(Category.id == data["category_id"]))
        cat = cat_r.scalar_one_or_none()
        if cat: data["category_name"] = cat.name
    if data.get("brand_id"):
        br_r = await db.execute(select(Brand).where(Brand.id == data["brand_id"]))
        br = br_r.scalar_one_or_none()
        if br: data["brand_name"] = br.name

    # 嵌套数据：images/attrs 先删后插，SKUs 软删旧 + 插入新
    skus_data = data.pop("skus", None)
    images_data = data.pop("images", None)
    attrs_data = data.pop("attrs", None)

    # 更新主记录
    for k, v in data.items():
        if v is not None: setattr(product, k, v)

    db.add(product)
    await db.flush()

    # 更新 images（直接删旧插新，无外键依赖）
    if images_data is not None:
        img_result = await db.execute(
            select(ProductImage).where(ProductImage.product_id == product_id)
        )
        for img in img_result.scalars().all():
            await db.delete(img)
        for img in images_data:
            db.add(ProductImage(product_id=product_id, **img))

    # 更新 attrs（直接删旧插新，无外键依赖）
    if attrs_data is not None:
        attr_result = await db.execute(
            select(ProductAttr).where(ProductAttr.product_id == product_id)
        )
        for attr in attr_result.scalars().all():
            await db.delete(attr)
        for attr in attrs_data:
            db.add(ProductAttr(product_id=product_id, **attr))

    # 更新 SKUs（软删旧的，插入新的）
    if skus_data is not None:
        sku_result = await db.execute(
            select(ProductSku).where(
                ProductSku.product_id == product_id, ProductSku.deleted_at.is_(None)
            )
        )
        now = datetime.now(timezone.utc)
        for sku in sku_result.scalars().all():
            sku.deleted_at = now
            db.add(sku)
        for s in skus_data:
            db.add(ProductSku(product_id=product_id, **s))

    # 重算价格区间
    new_sku_result = await db.execute(
        select(ProductSku).where(
            ProductSku.product_id == product_id, ProductSku.deleted_at.is_(None)
        )
    )
    new_skus = new_sku_result.scalars().all()
    if new_skus:
        product.min_price = min(s.price for s in new_skus)
        product.max_price = max(s.price for s in new_skus)
    db.add(product)
    await db.flush()
    return product


async def delete_product(db: AsyncSession, product_id: int) -> None:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product: raise NotFound("商品不存在")
    product.deleted_at = datetime.now(timezone.utc)
    db.add(product)
    await db.flush()


async def toggle_on_sale(db: AsyncSession, product_id: int) -> Product:
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )
    product = result.scalar_one_or_none()
    if not product: raise NotFound("商品不存在")
    product.is_on_sale = not product.is_on_sale
    db.add(product)
    await db.flush()
    return product


# ---- Order (T3) ----
from app.models.order import Order, OrderItem, OrderStatusLog
from app.models.payment import Payment, Shipment
from sqlalchemy import func


async def list_all_orders(db: AsyncSession, status: str = "",
                          page: int = 1, page_size: int = 20) -> tuple[list, int]:
    conditions = [Order.deleted_at.is_(None)]
    if status:
        conditions.append(Order.status == status)

    total_r = await db.execute(select(func.count()).select_from(Order).where(*conditions))
    total = total_r.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Order).where(*conditions).order_by(Order.created_at.desc())
        .offset(offset).limit(page_size)
    )
    orders = result.scalars().all()

    items = [{
        "id": o.id, "order_no": o.order_no, "user_id": o.user_id,
        "status": o.status, "pay_amount": o.pay_amount,
        "receiver_name": o.receiver_name, "created_at": str(o.created_at),
    } for o in orders]

    return items, total


async def ship_order(db: AsyncSession, order_id: int, carrier: str = "",
                     tracking_no: str = "") -> dict:
    result = await db.execute(
        select(Order).where(Order.id == order_id, Order.deleted_at.is_(None))
    )
    order = result.scalar_one_or_none()
    if not order: raise NotFound("订单不存在")
    if order.status != "paid":
        raise NotFound("只能对已付款的订单发货")

    now = datetime.now(timezone.utc)
    order.status = "shipped"
    order.shipped_at = now
    db.add(order)

    # 创建物流记录
    shipment = Shipment(
        order_id=order_id, carrier=carrier, tracking_no=tracking_no,
        status="shipped", shipped_at=now,
    )
    db.add(shipment)

    # 状态日志
    db.add(OrderStatusLog(
        order_id=order_id, from_status="paid", to_status="shipped",
        operator="admin",
    ))

    await db.flush()
    return {"order_id": order_id, "status": "shipped"}


async def refund_order(db: AsyncSession, order_id: int) -> dict:
    result = await db.execute(
        select(Order).where(Order.id == order_id, Order.deleted_at.is_(None))
    )
    order = result.scalar_one_or_none()
    if not order: raise NotFound("订单不存在")
    if order.status not in ("paid", "shipped"):
        raise NotFound("只能对已付款/已发货的订单退款")

    now = datetime.now(timezone.utc)
    from_status = order.status
    order.status = "refunded"
    db.add(order)

    # 恢复库存
    items_result = await db.execute(
        select(OrderItem).where(OrderItem.order_id == order_id)
    )
    for item in items_result.scalars().all():
        sku_r = await db.execute(select(ProductSku).where(ProductSku.id == item.sku_id))
        sku = sku_r.scalar_one_or_none()
        if sku:
            sku.stock += item.quantity
            db.add(sku)

    # 更新支付状态
    pay_r = await db.execute(select(Payment).where(Payment.order_id == order_id))
    payment = pay_r.scalar_one_or_none()
    if payment:
        payment.status = "refunded"
        db.add(payment)

    # 状态日志
    db.add(OrderStatusLog(
        order_id=order_id, from_status=from_status, to_status="refunded",
        operator="admin",
    ))

    await db.flush()
    return {"order_id": order_id, "status": "refunded"}


# ---- Knowledge (Step B) ----
from app.models.knowledge import KnowledgeCategory, KnowledgeDocument, KnowledgeChunk


async def create_knowledge_doc(db: AsyncSession, data: dict) -> KnowledgeDocument:
    doc = KnowledgeDocument(
        category_id=data.get("category_id"),
        title=data["title"],
        content=data["content"],
        source_type=data.get("source_type", "manual"),
        status="draft",
    )
    db.add(doc)
    await db.flush()
    return doc


async def update_knowledge_doc(db: AsyncSession, doc_id: int, data: dict) -> KnowledgeDocument:
    result = await db.execute(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == doc_id, KnowledgeDocument.deleted_at.is_(None)
        )
    )
    doc = result.scalar_one_or_none()
    if not doc: raise NotFound("文档不存在")

    for k, v in data.items():
        if v is not None: setattr(doc, k, v)
    db.add(doc)
    await db.flush()
    return doc


async def delete_knowledge_doc(db: AsyncSession, doc_id: int) -> None:
    result = await db.execute(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == doc_id, KnowledgeDocument.deleted_at.is_(None)
        )
    )
    doc = result.scalar_one_or_none()
    if not doc: raise NotFound("文档不存在")
    now = datetime.now(timezone.utc)
    doc.deleted_at = now

    # 同时删除关联的分块
    chunks_result = await db.execute(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id)
    )
    for chunk in chunks_result.scalars().all():
        await db.delete(chunk)

    db.add(doc)
    await db.flush()


async def reindex_document(db: AsyncSession, doc_id: int) -> dict:
    """重新分块 + 向量化 + 存入 knowledge_chunks"""
    import time
    from app.rag.chunker import chunk_text
    from app.rag.embedding import embed_texts

    t_total = time.time()

    result = await db.execute(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == doc_id, KnowledgeDocument.deleted_at.is_(None)
        )
    )
    doc = result.scalar_one_or_none()
    if not doc: raise NotFound("文档不存在")
    print(f"\n[Reindex] 开始处理: \"{doc.title}\" ({len(doc.content)} 字)")

    # 删除旧分块
    old_chunks = await db.execute(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id)
    )
    old_cnt = 0
    for c in old_chunks.scalars().all():
        await db.delete(c)
        old_cnt += 1
    await db.flush()
    if old_cnt > 0:
        print(f"[Reindex] 清理旧分块: {old_cnt} 条")

    # 语义分块（标题层级 + QA配对 + 边界感知）
    t_chunk = time.time()
    chunk_data = chunk_text(doc.content)
    texts = [c["text"] for c in chunk_data]
    qa_cnt = sum(1 for c in chunk_data if c["metadata"].get("type") == "qa")
    avg_len = sum(len(t) for t in texts) // max(len(texts), 1)
    print(f"[Reindex] 分块完成: {len(texts)} chunks (QA:{qa_cnt}), 均{avg_len}字, {time.time()-t_chunk:.1f}s")

    # 生成嵌入
    t_emb = time.time()
    embeddings = await embed_texts(texts, text_type="document")
    print(f"[Reindex] 嵌入完成: {len(embeddings)} 个 {len(embeddings[0])}d 向量, {time.time()-t_emb:.1f}s")

    # 存入
    for i, (cd, emb) in enumerate(zip(chunk_data, embeddings)):
        chunk = KnowledgeChunk(
            document_id=doc_id,
            chunk_index=i,
            content=cd["text"],
            token_count=len(cd["text"]),
            embedding=emb,
            metadata=cd["metadata"],
        )
        db.add(chunk)

    # 更新文档状态
    doc.chunk_count = len(texts)
    doc.status = "published"
    db.add(doc)
    await db.flush()

    print(f"[Reindex] 完成: {doc.chunk_count} chunks, 总耗时 {time.time()-t_total:.1f}s\n")
    return {"chunk_count": len(texts), "status": doc.status}


async def list_knowledge_docs(db: AsyncSession, keyword: str = "",
                              page: int = 1, page_size: int = 20) -> tuple[list, int]:
    """列出知识文档（分页+搜索）"""
    conditions = [KnowledgeDocument.deleted_at.is_(None)]
    if keyword:
        conditions.append(KnowledgeDocument.title.ilike(f"%{keyword}%"))

    total_r = await db.execute(
        select(func.count()).select_from(KnowledgeDocument).where(*conditions)
    )
    total = total_r.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        select(KnowledgeDocument).where(*conditions)
        .order_by(KnowledgeDocument.updated_at.desc())
        .offset(offset).limit(page_size)
    )
    docs = result.scalars().all()

    items = [{
        "id": d.id, "title": d.title, "source_type": d.source_type,
        "status": d.status, "chunk_count": d.chunk_count,
        "category_id": d.category_id,
        "created_at": str(d.created_at),
        "updated_at": str(d.updated_at),
    } for d in docs]

    return items, total


async def get_knowledge_doc_detail(db: AsyncSession, doc_id: int) -> dict:
    """获取单篇文档详情（含内容）"""
    result = await db.execute(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == doc_id,
            KnowledgeDocument.deleted_at.is_(None),
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFound("文档不存在")

    # get chunks
    chunks_r = await db.execute(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id)
        .order_by(KnowledgeChunk.chunk_index)
    )
    chunks = [{"id": c.id, "index": c.chunk_index, "content": c.content[:200], "tokens": c.token_count} for c in chunks_r.scalars().all()]

    return {
        "id": doc.id, "title": doc.title, "content": doc.content,
        "source_type": doc.source_type, "status": doc.status,
        "chunk_count": doc.chunk_count, "category_id": doc.category_id,
        "created_at": str(doc.created_at),
        "updated_at": str(doc.updated_at),
        "chunks": chunks,
    }
