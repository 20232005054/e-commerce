-- ============================================================================
-- 电商 + AI 智能客服平台 - 数据库初始化脚本
-- 技术栈: PostgreSQL 17 + pgvector + Python 3.11 + FastAPI
-- 设计原则:
--   1. 订单/支付做快照冗余，防止源数据变更影响历史
--   2. 高频查询字段冗余，减少 JOIN
--   3. 计数器缓存字段，避免实时 COUNT
--   4. 核心实体统一软删除
--   5. JSONB 存半结构化数据（规格、地址、日志）
-- ============================================================================

-- 启用扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";       -- 模糊搜索
CREATE EXTENSION IF NOT EXISTS "vector";         -- pgvector
CREATE EXTENSION IF NOT EXISTS "fuzzystrmatch";  -- 字符串相似度

-- ============================================================================
-- 第一层：用户与权限
-- ============================================================================

-- 用户表
CREATE TABLE users (
    id              BIGSERIAL PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    email           VARCHAR(100) NOT NULL UNIQUE,
    phone           VARCHAR(20),
    password_hash   VARCHAR(255) NOT NULL,
    avatar_url      VARCHAR(500),
    nickname        VARCHAR(50),
    gender          SMALLINT DEFAULT 0,         -- 0未知 1男 2女
    role            VARCHAR(20) DEFAULT 'user',  -- "user" / "admin"
    birthday        DATE,
    status          SMALLINT DEFAULT 1,         -- 1正常 0禁用 -1注销
    last_login_at   TIMESTAMPTZ,
    last_login_ip   INET,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ                 -- 软删除
);

CREATE INDEX idx_users_email   ON users(email)   WHERE deleted_at IS NULL;
CREATE INDEX idx_users_phone   ON users(phone)   WHERE deleted_at IS NULL;
CREATE INDEX idx_users_created ON users(created_at DESC);

-- 用户收货地址（最多保留20条，配合前端限制）
CREATE TABLE user_addresses (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT       NOT NULL REFERENCES users(id),
    receiver_name   VARCHAR(50)  NOT NULL,
    receiver_phone  VARCHAR(20)  NOT NULL,
    province        VARCHAR(50)  NOT NULL,
    city            VARCHAR(50)  NOT NULL,
    district        VARCHAR(50)  NOT NULL,
    detail          VARCHAR(255) NOT NULL,
    address_tag     VARCHAR(20),               -- "家" / "公司" / "学校"
    is_default      BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

CREATE INDEX idx_addresses_user ON user_addresses(user_id) WHERE deleted_at IS NULL;

-- ============================================================================
-- 第二层：商品与分类
-- ============================================================================

-- 分类（最多3级，用 path 冗余避免递归查询）
CREATE TABLE categories (
    id              SERIAL PRIMARY KEY,
    parent_id       INT REFERENCES categories(id),
    name            VARCHAR(50)  NOT NULL,
    slug            VARCHAR(50)  NOT NULL UNIQUE,
    sort_order      INT DEFAULT 0,
    icon_url        VARCHAR(500),
    is_visible      BOOLEAN DEFAULT TRUE,
    level           SMALLINT DEFAULT 1,        -- 1一级 2二级 3三级
    path            VARCHAR(255),              -- "1/5/12" 祖先链
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

CREATE INDEX idx_categories_parent ON categories(parent_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_categories_path   ON categories(path);
CREATE INDEX idx_categories_level  ON categories(level) WHERE deleted_at IS NULL;

-- 品牌
CREATE TABLE brands (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL UNIQUE,
    logo_url        VARCHAR(500),
    description     TEXT,
    sort_order      INT DEFAULT 0,
    is_visible      BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

-- 商品主表（核心查询表，包含大量冗余字段）
CREATE TABLE products (
    id              BIGSERIAL PRIMARY KEY,
    title           VARCHAR(200) NOT NULL,
    subtitle        VARCHAR(200),
    spu_code        VARCHAR(50) UNIQUE,
    category_id     INT NOT NULL REFERENCES categories(id),
    brand_id        INT REFERENCES brands(id),

    -- 冗余字段：避免列表页大量 JOIN
    category_name   VARCHAR(50)  NOT NULL,
    brand_name      VARCHAR(100),

    -- 价格区间（取自 SKU 表聚合，写入时维护）
    min_price       DECIMAL(12,2) NOT NULL,
    max_price       DECIMAL(12,2) NOT NULL,

    -- 主图与详情
    main_image      VARCHAR(500),
    description     TEXT,                      -- 纯文本简介
    detail_html     TEXT,                      -- 富文本详情

    -- 计数器缓存（避免实时 COUNT）
    sales_count     INT DEFAULT 0,
    review_count    INT DEFAULT 0,
    avg_rating      DECIMAL(2,1) DEFAULT 0,

    -- 状态标记
    is_on_sale      BOOLEAN DEFAULT TRUE,
    is_new          BOOLEAN DEFAULT FALSE,
    is_recommended  BOOLEAN DEFAULT FALSE,
    sort_order      INT DEFAULT 0,

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

-- 核心查询索引
CREATE INDEX idx_products_category ON products(category_id)
    WHERE deleted_at IS NULL AND is_on_sale = TRUE;
CREATE INDEX idx_products_brand    ON products(brand_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_products_minprice ON products(min_price)  WHERE deleted_at IS NULL AND is_on_sale = TRUE;
CREATE INDEX idx_products_sales    ON products(sales_count DESC) WHERE deleted_at IS NULL;
CREATE INDEX idx_products_created  ON products(created_at DESC) WHERE deleted_at IS NULL;
CREATE INDEX idx_products_rating   ON products(avg_rating DESC) WHERE deleted_at IS NULL;
-- 全文检索（配合 pgvector 混合搜索）
CREATE INDEX idx_products_title_fts ON products
    USING gin(to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(description, '')));

-- 商品轮播图
CREATE TABLE product_images (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    image_url       VARCHAR(500) NOT NULL,
    sort_order      INT DEFAULT 0,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_images_product ON product_images(product_id);

-- SKU 表（商品规格组合）
CREATE TABLE product_skus (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT NOT NULL REFERENCES products(id),
    sku_code        VARCHAR(100) UNIQUE,
    spec_desc       VARCHAR(200),              -- "白色 / M码"
    price           DECIMAL(12,2) NOT NULL,
    original_price  DECIMAL(12,2),             -- 划线价
    stock           INT NOT NULL DEFAULT 0,
    image_url       VARCHAR(500),
    is_enabled      BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

CREATE INDEX idx_skus_product ON product_skus(product_id) WHERE deleted_at IS NULL;

-- 商品规格参数（EAV 模式）
CREATE TABLE product_attrs (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    attr_name       VARCHAR(50)  NOT NULL,     -- "屏幕尺寸"
    attr_value      VARCHAR(200) NOT NULL,     -- "6.7英寸"
    sort_order      INT DEFAULT 0
);

CREATE INDEX idx_attrs_product ON product_attrs(product_id);

-- ============================================================================
-- 第三层：用户收藏
-- ============================================================================

CREATE TABLE user_favorites (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES users(id),
    product_id      BIGINT NOT NULL REFERENCES products(id),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    -- 防止重复收藏
    UNIQUE (user_id, product_id)
);

CREATE INDEX idx_favorites_user    ON user_favorites(user_id);
CREATE INDEX idx_favorites_product ON user_favorites(product_id);

-- ============================================================================
-- 第四层：购物车与订单
-- ============================================================================

-- 购物车（DB 持久化 + Redis 热数据层）
CREATE TABLE cart_items (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES users(id),
    product_id      BIGINT NOT NULL REFERENCES products(id),
    sku_id          BIGINT NOT NULL REFERENCES product_skus(id),
    quantity        INT NOT NULL DEFAULT 1 CHECK (quantity > 0),
    is_selected     BOOLEAN DEFAULT TRUE,

    -- 冗余：避免展示购物车时 JOIN
    product_title   VARCHAR(200) NOT NULL,
    product_image   VARCHAR(500),
    sku_spec        VARCHAR(200),
    price           DECIMAL(12,2) NOT NULL,     -- 加入时的价格快照

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_cart_user_sku ON cart_items(user_id, sku_id);

-- 订单表
CREATE TABLE orders (
    id              BIGSERIAL PRIMARY KEY,
    order_no        VARCHAR(32) NOT NULL UNIQUE,

    user_id         BIGINT NOT NULL REFERENCES users(id),

    -- 订单状态机:
    --   pending_pay → paid → shipped → received → completed
    --   pending_pay → cancelled
    --   paid → refunding → refunded
    --   received → returning → returned
    status          VARCHAR(20) NOT NULL DEFAULT 'pending_pay',

    -- 地址快照（下单时固化）
    receiver_name    VARCHAR(50)  NOT NULL,
    receiver_phone   VARCHAR(20)  NOT NULL,
    receiver_address TEXT         NOT NULL,

    -- 金额快照
    total_amount    DECIMAL(12,2) NOT NULL,     -- 商品总价
    discount_amount DECIMAL(12,2) DEFAULT 0,    -- 优惠金额
    freight_amount  DECIMAL(12,2) DEFAULT 0,    -- 运费
    pay_amount      DECIMAL(12,2) NOT NULL,     -- 实付

    user_remark     VARCHAR(500),

    -- 时间节点
    paid_at         TIMESTAMPTZ,
    shipped_at      TIMESTAMPTZ,
    received_at     TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,                -- 自动确认收货
    cancelled_at    TIMESTAMPTZ,

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ                 -- 用户端软删除
);

CREATE INDEX idx_orders_user    ON orders(user_id, created_at DESC);
CREATE INDEX idx_orders_no      ON orders(order_no);
CREATE INDEX idx_orders_status  ON orders(status) WHERE deleted_at IS NULL;
CREATE INDEX idx_orders_created ON orders(created_at DESC);

-- 订单商品明细
CREATE TABLE order_items (
    id              BIGSERIAL PRIMARY KEY,
    order_id        BIGINT NOT NULL REFERENCES orders(id),
    product_id      BIGINT NOT NULL REFERENCES products(id),
    sku_id          BIGINT NOT NULL REFERENCES product_skus(id),
    quantity        INT NOT NULL,

    -- 商品快照（下单时固化）
    product_title   VARCHAR(200) NOT NULL,
    product_image   VARCHAR(500),
    sku_spec        VARCHAR(200),
    unit_price      DECIMAL(12,2) NOT NULL,
    total_price     DECIMAL(12,2) NOT NULL,

    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_orderitems_order ON order_items(order_id);

-- 订单状态变更记录（审计溯源）
CREATE TABLE order_status_logs (
    id              BIGSERIAL PRIMARY KEY,
    order_id        BIGINT NOT NULL REFERENCES orders(id),
    from_status     VARCHAR(20),
    to_status       VARCHAR(20) NOT NULL,
    operator        VARCHAR(50),               -- "user" / "system" / "admin:123"
    remark          VARCHAR(500),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_statuslogs_order ON order_status_logs(order_id);

-- ============================================================================
-- 第五层：支付与物流
-- ============================================================================

-- 支付记录（第一阶段模拟支付，预留第三方接口字段）
CREATE TABLE payments (
    id              BIGSERIAL PRIMARY KEY,
    order_id        BIGINT NOT NULL REFERENCES orders(id),
    pay_no          VARCHAR(64) UNIQUE,        -- 内部支付流水号
    pay_method      VARCHAR(20) NOT NULL,      -- "mock" / "alipay" / "wechat"
    pay_amount      DECIMAL(12,2) NOT NULL,

    -- 第三方支付对接字段（预留）
    third_party_no  VARCHAR(64),               -- 第三方支付流水号
    third_party_url VARCHAR(500),              -- 支付链接/二维码
    third_party_raw JSONB,                     -- 第三方回调原始数据

    status          VARCHAR(20) NOT NULL DEFAULT 'pending',
    -- pending → success / failed / refunded

    paid_at         TIMESTAMPTZ,
    expire_at       TIMESTAMPTZ,               -- 支付超时（默认创建后30分钟）

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_payments_order ON payments(order_id);

-- 物流信息
CREATE TABLE shipments (
    id              BIGSERIAL PRIMARY KEY,
    order_id        BIGINT NOT NULL REFERENCES orders(id),
    carrier         VARCHAR(50),               -- 物流公司
    tracking_no     VARCHAR(100),              -- 运单号
    status          VARCHAR(20) DEFAULT 'pending',
    shipped_at      TIMESTAMPTZ,
    delivered_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_shipments_order ON shipments(order_id);

-- ============================================================================
-- 第六层：商品评价（必须购买后才能评价）
-- ============================================================================

CREATE TABLE product_reviews (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT NOT NULL REFERENCES products(id),
    user_id         BIGINT NOT NULL REFERENCES users(id),
    order_id        BIGINT NOT NULL REFERENCES orders(id), -- 强制关联订单
    rating          SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    content         TEXT,
    images          JSONB DEFAULT '[]',
    reply_content   TEXT,                      -- 商家回复
    reply_at        TIMESTAMPTZ,
    is_anonymous    BOOLEAN DEFAULT FALSE,

    -- 用户快照
    user_nickname   VARCHAR(50),
    user_avatar     VARCHAR(500),

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ,

    -- 一个订单同一商品只能评价一次
    UNIQUE (order_id, product_id, user_id)
);

CREATE INDEX idx_reviews_product ON product_reviews(product_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_reviews_user    ON product_reviews(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_reviews_rating  ON product_reviews(product_id, rating) WHERE deleted_at IS NULL;

-- ============================================================================
-- 第七层：营销（优惠券）
-- ============================================================================

CREATE TABLE coupons (
    id               SERIAL PRIMARY KEY,
    name             VARCHAR(100) NOT NULL,
    coupon_type      VARCHAR(20)  NOT NULL,     -- "fixed"满减 / "percent"折扣
    threshold_amount DECIMAL(12,2),             -- 使用门槛
    discount_value   DECIMAL(12,2) NOT NULL,    -- 减免金额或折扣率
    total_count      INT,
    used_count       INT DEFAULT 0,             -- 冗余计数器
    per_user_limit   INT DEFAULT 1,
    start_at         TIMESTAMPTZ NOT NULL,
    end_at           TIMESTAMPTZ NOT NULL,
    status           VARCHAR(20) DEFAULT 'active',
    created_at       TIMESTAMPTZ DEFAULT NOW(),
    updated_at       TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE user_coupons (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES users(id),
    coupon_id       INT NOT NULL REFERENCES coupons(id),
    order_id        BIGINT REFERENCES orders(id),
    status          VARCHAR(20) DEFAULT 'unused', -- "unused" / "used" / "expired"
    used_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_usercoupons_user ON user_coupons(user_id, status);

-- ============================================================================
-- 第八层：AI 客服知识库（RAG 核心）
-- ============================================================================

-- 知识库分类
CREATE TABLE knowledge_categories (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,      -- "商品FAQ" / "退换货政策" / "物流说明"
    description     TEXT,
    sort_order      INT DEFAULT 0,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

-- 知识文档
CREATE TABLE knowledge_documents (
    id              BIGSERIAL PRIMARY KEY,
    category_id     INT REFERENCES knowledge_categories(id),
    title           VARCHAR(200) NOT NULL,
    content         TEXT NOT NULL,
    source_type     VARCHAR(20) DEFAULT 'manual', -- "manual" / "product_desc" / "policy" / "faq"
    source_id       BIGINT,                     -- 关联源ID（如 product_id）
    chunk_count     INT DEFAULT 0,
    status          VARCHAR(20) DEFAULT 'draft',  -- "draft" / "published" / "archived"
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

-- 知识分块 + 向量（RAG 核心表）
-- DashScope text-embedding-v3: 512维
CREATE TABLE knowledge_chunks (
    id              BIGSERIAL PRIMARY KEY,
    document_id     BIGINT NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    chunk_index     INT NOT NULL,               -- 在原文档中的顺序
    content         TEXT NOT NULL,              -- 分块文本
    token_count     INT,                        -- Token 数估算
    embedding       VECTOR(512),                -- DashScope text-embedding-v3 (512维)
    metadata        JSONB DEFAULT '{}',         -- {"product_id": 123, "category": "phone"}
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 向量相似度索引（HNSW, cosine 距离）
CREATE INDEX idx_chunks_embedding ON knowledge_chunks
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 200);

CREATE INDEX idx_chunks_document ON knowledge_chunks(document_id);

-- 全文检索索引（混合搜索用）
CREATE INDEX idx_chunks_content_fts ON knowledge_chunks
    USING gin(to_tsvector('simple', content));

-- 检索日志（RAG 评估和优化）
CREATE TABLE knowledge_retrieval_logs (
    id              BIGSERIAL PRIMARY KEY,
    query_text      TEXT NOT NULL,
    query_embedding VECTOR(512),
    top_k           INT DEFAULT 5,
    retrieved_ids   JSONB,                      -- 检索到的 chunk IDs
    scores          JSONB,                      -- 对应相似度分数
    user_feedback   SMALLINT,                   -- 1有用 0无用 NULL未评价
    latency_ms      INT,
    session_id      VARCHAR(64),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 第九层：AI 客服对话
-- ============================================================================

CREATE TABLE chat_sessions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         BIGINT REFERENCES users(id),

    -- 用户当前上下文
    context_product_id BIGINT,
    context_order_id   BIGINT,

    title           VARCHAR(200),               -- AI 自动生成标题
    status          VARCHAR(20) DEFAULT 'active', -- "active" / "closed" / "transferred"

    -- 统计
    message_count     INT DEFAULT 0,
    first_response_ms INT,                      -- 首响应用时
    total_latency_ms  INT,

    -- 用户评价
    rating          SMALLINT CHECK (rating BETWEEN 1 AND 5),
    feedback        TEXT,

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_chats_user   ON chat_sessions(user_id, created_at DESC);
CREATE INDEX idx_chats_status ON chat_sessions(status);

-- 对话消息
CREATE TABLE chat_messages (
    id              BIGSERIAL PRIMARY KEY,
    session_id      UUID NOT NULL REFERENCES chat_sessions(id),
    role            VARCHAR(20) NOT NULL,        -- "user" / "assistant" / "system"

    content         TEXT NOT NULL,

    -- Agent 元数据
    agent_name      VARCHAR(50),                -- 由哪个 Agent 生成
    intent          VARCHAR(50),                -- 识别到的意图

    -- RAG 引用
    retrieved_chunks JSONB,                     -- [{"chunk_id": 1, "score": 0.95, "content": "..."}]

    -- Token 统计
    prompt_tokens     INT,
    completion_tokens INT,

    -- 扩展
    metadata        JSONB DEFAULT '{}',

    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_messages_session ON chat_messages(session_id, created_at);

-- Agent 执行日志（调试和监控）
CREATE TABLE agent_execution_logs (
    id              BIGSERIAL PRIMARY KEY,
    session_id      UUID REFERENCES chat_sessions(id),
    message_id      BIGINT REFERENCES chat_messages(id),
    agent_name      VARCHAR(50),
    node_name       VARCHAR(100),               -- LangGraph 节点名
    input_state     JSONB,
    output_state    JSONB,
    tool_calls      JSONB,
    latency_ms      INT,
    error_message   TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_agentlogs_session ON agent_execution_logs(session_id);

-- ============================================================================
-- 第十层：系统日志
-- ============================================================================

CREATE TABLE system_logs (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT,
    action          VARCHAR(50)  NOT NULL,      -- "user.login" / "order.create"
    target_type     VARCHAR(50),                -- "order" / "product"
    target_id       BIGINT,
    detail          JSONB,
    ip              INET,
    user_agent      VARCHAR(500),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_logs_action ON system_logs(action, created_at DESC);
CREATE INDEX idx_logs_user   ON system_logs(user_id, created_at DESC);

-- ============================================================================
-- 初始化数据：默认分类
-- ============================================================================

INSERT INTO categories (id, name, slug, level, path) VALUES
    (1,  '手机数码', 'phone-digital', 1, '1'),
    (2,  '电脑办公', 'computer-office', 1, '2'),
    (3,  '家用电器', 'home-appliance', 1, '3'),
    (4,  '服饰鞋包', 'fashion', 1, '4'),
    (5,  '食品生鲜', 'food', 1, '5'),
    (6,  '美妆个护', 'beauty', 1, '6'),
    (7,  '家居家装', 'home', 1, '7'),
    (8,  '图书文娱', 'books', 1, '8'),
    -- 二级分类
    (11, '手机',    'phone',    1, '1/11'),
    (12, '平板',    'tablet',   1, '1/12'),
    (13, '耳机',    'earphone', 1, '1/13'),
    (21, '笔记本',  'laptop',   2, '2/21'),
    (22, '台式机',  'desktop',  2, '2/22'),
    (31, '空调',    'ac',       3, '3/31'),
    (32, '冰箱',    'fridge',   3, '3/32'),
    (33, '洗衣机',  'washer',   3, '3/33');

UPDATE categories SET parent_id = 1  WHERE id IN (11, 12, 13);
UPDATE categories SET parent_id = 2  WHERE id IN (21, 22);
UPDATE categories SET parent_id = 3  WHERE id IN (31, 32, 33);

-- ============================================================================
-- 完成
-- ============================================================================
COMMENT ON DATABASE ecommerce IS '电商+AI智能客服平台数据库';
