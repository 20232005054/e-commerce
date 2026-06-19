"""验证全部 21 个 ORM 模型编译和建表"""
import pytest
from sqlalchemy import text as sql_text


# ---- 测试 1：模型导入 + Metadata 注册 ----
def test_all_models_registered():
    """所有模型类导入后自动注册到 Base.metadata"""
    from app.models import Base
    tables = Base.metadata.tables

    expected = [
        "users", "user_addresses",
        "categories", "brands", "products", "product_images",
        "product_skus", "product_attrs", "product_reviews",
        "user_favorites",
        "cart_items",
        "orders", "order_items", "order_status_logs",
        "payments", "shipments",
        "coupons", "user_coupons",
        "knowledge_categories", "knowledge_documents",
        "knowledge_chunks", "knowledge_retrieval_logs",
        "chat_sessions", "chat_messages", "agent_execution_logs",
        "system_logs",
    ]

    for name in expected:
        assert name in tables, f"表 {name} 未注册到 metadata"


# ---- 测试 2：Create All Tables ----
@pytest.mark.anyio
async def test_create_all_tables(db):
    """验证全部表可以在测试库中创建"""
    from app.models import Base
    tables = Base.metadata.tables

    # 查询 PostgreSQL 确认表存在
    result = await db.execute(sql_text(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
    ))
    created = {row[0] for row in result.fetchall()}

    for name in tables:
        assert name in created, f"表 {name} 未在数据库中创建"

    assert len(created) >= 20  # 至少 20 张表（含测试临时表）


# ---- 测试 3：插入关联数据 ----
@pytest.mark.anyio
async def test_insert_related_data(db):
    """插入用户→分类→品牌→商品→SKU 完整链"""
    from datetime import datetime
    from app.models.user import User
    from app.models.product import Category, Brand, Product, ProductSku

    user = User(username="shop_test", email="shop@test.com", password_hash="hash")
    db.add(user)
    await db.flush()

    cat = Category(name="手机", slug="phone", level=1, path="1")
    db.add(cat)
    await db.flush()

    brand = Brand(name="Apple")
    db.add(brand)
    await db.flush()

    product = Product(
        title="iPhone 16",
        category_id=cat.id,
        brand_id=brand.id,
        category_name=cat.name,
        brand_name=brand.name,
        min_price=5999.0,
        max_price=8999.0,
    )
    db.add(product)
    await db.flush()

    sku = ProductSku(
        product_id=product.id,
        spec_desc="黑色 / 128GB",
        price=5999.0,
        stock=100,
    )
    db.add(sku)
    await db.flush()

    assert product.id is not None
    assert sku.id is not None


# ---- 测试 4：Vector 模型 ----
@pytest.mark.anyio
async def test_knowledge_chunk(db):
    """验证知识库模型可用（含 Vector 列）"""
    from app.models.knowledge import (
        KnowledgeCategory, KnowledgeDocument, KnowledgeChunk,
    )

    kc = KnowledgeCategory(name="FAQ")
    db.add(kc)
    await db.flush()

    doc = KnowledgeDocument(category_id=kc.id, title="物流说明", content="通常 24 小时内发货")
    db.add(doc)
    await db.flush()

    chunk = KnowledgeChunk(
        document_id=doc.id,
        chunk_index=0,
        content="通常 24 小时内发货",
        token_count=5,
        embedding=[0.1] * 512,
    )
    db.add(chunk)
    await db.flush()

    assert chunk.id is not None
    assert chunk.embedding is not None
