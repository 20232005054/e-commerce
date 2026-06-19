# 数据库设计文档

## 技术信息

| 项目 | 选型 |
|------|------|
| 数据库 | PostgreSQL 17 |
| 向量扩展 | pgvector 0.7+ |
| 嵌入模型 | 阿里云 DashScope text-embedding-v3 (512维) |
| 嵌入维度 | **512**（精度与性能平衡） |

---

## 设计原则

### 1. 快照冗余
订单和支付场景中，地址、商品名称、价格在下单时**固化为快照**存入订单表，防止源数据（用户改地址、商品调价）影响历史订单。

> 示例：`orders.receiver_address` 是完整的地址快照字符串，`order_items.product_title` 是购买时商品名。

### 2. 计数器缓存
高频但计算昂贵的聚合值（评论数、销量、平均评分）以**冗余字段**存储在 `products` 表中，避免每次列表查询都 COUNT。

> 维护方式：评论创建/删除时更新 `products.review_count` 和 `avg_rating`；支付完成时更新 `sales_count`。

### 3. 分类路径冗余
分类树形结构不用递归 CTE，在 `categories.path` 中以 `"1/5/12"` 格式存储祖先路径，LIKE 查询即可获取所有子分类。

### 4. 软删除
所有核心实体（用户、商品、订单、评价）统一使用 `deleted_at TIMESTAMPTZ` 字段，配合部分索引保持查询性能：

```sql
CREATE INDEX idx_products_category ON products(category_id) WHERE deleted_at IS NULL;
```

### 5. JSONB 灵活字段
半结构化数据使用 JSONB：
- `product_attrs`：商品规格参数
- `knowledge_chunks.metadata`：知识块关联信息
- `chat_messages.retrieved_chunks`：RAG 引用信息
- `agent_execution_logs.input_state / output_state`：Agent 执行状态

---

## 表结构总览（21张表）

### 用户域
| # | 表名 | 说明 |
|---|------|------|
| 1 | `users` | 用户账户 |
| 2 | `user_addresses` | 收货地址 |
| 3 | `user_favorites` | 商品收藏 |

### 商品域
| # | 表名 | 说明 |
|---|------|------|
| 4 | `categories` | 商品分类（树形） |
| 5 | `brands` | 品牌 |
| 6 | `products` | 商品主表（含计数器冗余） |
| 7 | `product_images` | 商品轮播图 |
| 8 | `product_skus` | 商品规格组合（价格+库存） |
| 9 | `product_attrs` | 商品规格参数 |
| 10 | `product_reviews` | 商品评价（必须购买） |

### 交易域
| # | 表名 | 说明 |
|---|------|------|
| 11 | `cart_items` | 购物车（DB持久化层） |
| 12 | `orders` | 订单主表（地址+金额快照） |
| 13 | `order_items` | 订单商品明细（快照） |
| 14 | `order_status_logs` | 订单状态变更日志 |
| 15 | `payments` | 支付记录（预留第三方接口） |
| 16 | `shipments` | 物流信息 |

### 营销域
| # | 表名 | 说明 |
|---|------|------|
| 17 | `coupons` | 优惠券模板 |
| 18 | `user_coupons` | 用户优惠券 |

### AI 客服域
| # | 表名 | 说明 |
|---|------|------|
| 19 | `knowledge_categories` | 知识库分类 |
| 20 | `knowledge_documents` | 知识文档 |
| 21 | `knowledge_chunks` | 知识分块+向量（RAG核心） |
| 22 | `knowledge_retrieval_logs` | 检索日志（评估用） |
| 23 | `chat_sessions` | 对话会话 |
| 24 | `chat_messages` | 对话消息 |
| 25 | `agent_execution_logs` | Agent执行日志（调试用） |

### 系统域
| # | 表名 | 说明 |
|---|------|------|
| 26 | `system_logs` | 系统操作日志 |

---

## 订单状态机

```
              ┌──────────────┐
              │  pending_pay │ ← 创建订单
              └──────┬───────┘
                     │
         ┌───────────┼───────────┐
         ▼           │           ▼
    ┌────────┐       │      ┌───────────┐
    │  paid  │       │      │ cancelled │ ← 超时/手动取消
    └───┬────┘       │      └───────────┘
        │            │
        ▼            │
   ┌─────────┐       │
   │ shipped │       │
   └────┬────┘       │
        │            │
        ▼            │
   ┌──────────┐      │
   │ received │      │
   └────┬─────┘      │
        │            │
   ┌────┼─────┐      │
   ▼    ▼     ▼      │
┌────┐ ┌────┐ ┌─────┐│
│com-│ │ret-│ │ret- ││
│ple-│ │urn-│ │urn- ││
│ted │ │ing │ │ed   ││
└────┘ └────┘ └─────┘│
        ▲      ▲     │
        └──────┘     │
    (退货流程)        │
                     │
    ┌────────┐       │
    │refund- │←──────┘ (从 paid 发起)
    │ing     │
    └───┬────┘
        ▼
    ┌─────────┐
    │refunded │
    └─────────┘
```

---

## 索引策略

| 类型 | 使用场景 | 示例 |
|------|---------|------|
| B-tree + WHERE | 软删除表的高频查询 | `WHERE deleted_at IS NULL` |
| HNSW | 向量相似度搜索 | `knowledge_chunks.embedding` |
| GIN (to_tsvector) | 全文检索 | `products.title_fts` |
| GIN (pg_trgm) | 模糊搜索 | 可用于商品搜索建议 |
| UNIQUE | 防重 | `cart_items(user_id, sku_id)` |

---

## 设计决策记录

| # | 决策 | 选择 | 原因 |
|---|------|------|------|
| 1 | 嵌入维度 | 512 | 精度与存储/性能的平衡点 |
| 2 | 分类层级 | 最多3级 | 电商场景够用，不必过度设计 |
| 3 | 评价权限 | 必须购买 | 防止刷评，`order_id` NOT NULL |
| 4 | 支付 | 第一阶段模拟 | 预留 `third_party_*` 字段 |
| 5 | 收藏夹 | 简单 UNIQUE 约束 | 一人一商品只能收藏一次 |
| 6 | 购物车持久化 | DB + Redis 双写 | Redis 热读，DB 防丢 + 跨设备 |
| 7 | 分块策略 | 先固定512 tokens + 128重叠 | 后续迭代优化 |
