# API 接口设计文档

## 设计约定

### 基础路径
```
/api                        # 所有 API 前缀
```

### 通用规范

| 项目 | 约定 |
|------|------|
| HTTP 方法 | GET(查) / POST(增) / PUT(改) / DELETE(删) |
| 资源命名 | 复数小写下划线：`/api/products` `/api/order_items` |
| 嵌套深度 | 最多 2 层：`/api/products/{id}/reviews` |
| 分页参数 | `?page=1&page_size=20` |
| 排序参数 | `?sort=created_at&order=desc` |
| 搜索参数 | `?keyword=手机&category=phone&min_price=1000&max_price=5000` |
| 认证方式 | Header: `Authorization: Bearer <jwt_token>` |
| 响应格式 | 统一 `{ "code":0, "message":"ok", "data":{} }` |

### 响应结构

```json
// 成功 - 单条数据
{
  "code": 0,
  "message": "ok",
  "data": { "id": 1, "title": "iPhone 16" }
}

// 成功 - 列表数据
{
  "code": 0,
  "message": "ok",
  "data": {
    "items": [...],
    "total": 100,
    "page": 1,
    "page_size": 20
  }
}

// 失败
{
  "code": 40101,
  "message": "用户名或密码错误",
  "detail": null
}
```

### 错误码区间

| 区间 | 含义 |
|------|------|
| 0 | 成功 |
| 400xx | 参数校验失败 / 业务逻辑错误 |
| 401xx | 认证相关 (未登录/密码错/Token过期) |
| 403xx | 权限不足 |
| 404xx | 资源不存在 |
| 409xx | 冲突 (重复收藏/库存不足) |
| 500xx | 服务端错误 |

---

## 一、认证模块 `/api/auth`

### POST `/api/auth/register` — 注册
```
Request:
{
  "username": "zhangsan",        // 必填 3-50字符
  "email": "zhangsan@mail.com",  // 必填
  "password": "Abc@123456",      // 必填 8-128字符
  "confirm_password": "Abc@123456"
}

Response:
{
  "code": 0,
  "data": {
    "user_id": 1,
    "username": "zhangsan"
  }
}
```

### POST `/api/auth/login` — 登录
```
Request:
{
  "username": "zhangsan",       // 用户名或邮箱均可
  "password": "Abc@123456"
}

Response:
{
  "code": 0,
  "data": {
    "access_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 86400,
    "user": {
      "id": 1,
      "username": "zhangsan",
      "nickname": "张三",
      "avatar_url": "..."
    }
  }
}
```

### POST `/api/auth/refresh` — 刷新 Token
```
Header: Authorization: Bearer <old_token>
Response: { "code":0, "data": { "access_token":"...", "expires_in":86400 } }
```

### POST `/api/auth/logout` — 登出（可选：Token 加入 Redis 黑名单）
```
Header: Authorization: Bearer <token>
Response: { "code":0, "message":"ok" }
```

---

## 二、用户模块 `/api/users` (需登录)

### GET `/api/users/me` — 当前用户信息
### PUT `/api/users/me` — 修改个人信息
```
Request:
{
  "nickname": "张三",
  "avatar_url": "...",
  "gender": 1,
  "birthday": "2000-01-01"
}
```

### GET `/api/users/me/addresses` — 地址列表
### POST `/api/users/me/addresses` — 新增地址
### PUT `/api/users/me/addresses/{id}` — 修改地址
### DELETE `/api/users/me/addresses/{id}` — 删除地址
### PUT `/api/users/me/addresses/{id}/default` — 设为默认

```
地址结构:
{
  "id": 1,
  "receiver_name": "张三",
  "receiver_phone": "13800138000",
  "province": "浙江省",
  "city": "杭州市",
  "district": "西湖区",
  "detail": "文三路 123 号",
  "address_tag": "公司",
  "is_default": true
}
```

---

## 三、分类模块 `/api/categories`

### GET `/api/categories` — 全部分类（树形）
```
Query: ?level=1              // 只返回一级分类
       ?parent_id=0          // 返回指定父级下的子分类
       ?tree=true            // 返回完整树形结构

Response (tree=true):
{
  "code": 0,
  "data": [
    {
      "id": 1,
      "name": "手机数码",
      "slug": "phone-digital",
      "level": 1,
      "icon_url": "...",
      "children": [
        { "id": 11, "name": "手机", "slug": "phone", "level": 2, "parent_id": 1 },
        { "id": 12, "name": "平板", "slug": "tablet", "level": 2, "parent_id": 1 }
      ]
    }
  ]
}
```

### GET `/api/categories/{slug}` — 分类详情（含推荐商品）

---

## 四、商品模块 `/api/products`

### GET `/api/products` — 商品列表
```
Query:
  ?keyword=手机               // 全文搜索
  &category=phone             // 分类 slug
  &brand_id=1                 // 品牌筛选
  &min_price=1000&max_price=5000
  &is_new=true                // 新品
  &is_recommended=true        // 推荐
  &sort=sales_count           // 排序：sales_count / min_price / avg_rating / created_at
  &order=desc
  &page=1&page_size=20

Response:
{
  "code": 0,
  "data": {
    "items": [
      {
        "id": 1,
        "title": "iPhone 16 Pro",
        "subtitle": "全新 A18 Pro 芯片",
        "main_image": "...",
        "min_price": 7999.00,
        "max_price": 12999.00,
        "category_name": "手机",
        "brand_name": "Apple",
        "sales_count": 1580,
        "avg_rating": 4.8,
        "is_new": true
      }
    ],
    "total": 156,
    "page": 1,
    "page_size": 20
  }
}
```

### GET `/api/products/{id}` — 商品详情
```
Response:
{
  "code": 0,
  "data": {
    "id": 1,
    "title": "iPhone 16 Pro",
    "subtitle": "全新 A18 Pro 芯片",
    "spu_code": "IP16P-001",
    "category_id": 11,
    "category_name": "手机",
    "brand_id": 2,
    "brand_name": "Apple",
    "min_price": 7999.00,
    "max_price": 12999.00,
    "main_image": "...",
    "description": "...",
    "detail_html": "<p>...</p>",
    "sales_count": 1580,
    "review_count": 234,
    "avg_rating": 4.8,
    "images": [                           // 轮播图
      { "id": 1, "image_url": "...", "sort_order": 0 }
    ],
    "skus": [                             // 规格
      {
        "id": 1,
        "sku_code": "IP16P-WH-256",
        "spec_desc": "白色 / 256GB",
        "price": 7999.00,
        "original_price": 8999.00,
        "stock": 100,
        "image_url": "..."
      }
    ],
    "attrs": [                            // 参数
      { "attr_name": "屏幕尺寸", "attr_value": "6.7英寸" },
      { "attr_name": "芯片", "attr_value": "A18 Pro" }
    ],
    "is_favorited": false                 // 当前用户是否已收藏
  }
}
```

### GET `/api/products/{id}/reviews` — 商品评价列表
```
Query: ?rating=5&page=1&page_size=10&sort=created_at

Response:
{
  "code": 0,
  "data": {
    "items": [
      {
        "id": 1,
        "user_nickname": "张***",         // 匿名时打码
        "user_avatar": "...",
        "rating": 5,
        "content": "非常好用",
        "images": ["url1", "url2"],
        "reply_content": null,
        "sku_spec": "白色 / 256GB",       // 冗余：评价对应的规格
        "created_at": "2026-06-15T10:30:00Z"
      }
    ],
    "rating_stats": {                     // 评分分布
      "avg": 4.8,
      "counts": { "5": 180, "4": 40, "3": 10, "2": 3, "1": 1 }
    },
    "total": 234,
    "page": 1,
    "page_size": 10
  }
}
```

### POST `/api/products/{id}/reviews` — 发表评价 (需登录+已购买)
```
Request:
{
  "order_id": 123,
  "sku_id": 1,
  "rating": 5,
  "content": "非常好用",
  "images": ["url1", "url2"],
  "is_anonymous": false
}
```

### GET `/api/products/hot` — 热销商品 Top N
### GET `/api/products/new` — 新品推荐
### GET `/api/brands` — 品牌列表

---

## 五、收藏模块 `/api/favorites` (需登录)

### GET `/api/favorites` — 收藏列表
```
Query: ?page=1&page_size=20

Response items 结构与商品列表一致，额外含 favorited_at
```

### POST `/api/favorites` — 添加收藏
```
Request: { "product_id": 1 }
Error:   40900 已收藏过该商品
```

### DELETE `/api/favorites/{product_id}` — 取消收藏

---

## 六、购物车模块 `/api/cart` (需登录)

### GET `/api/cart` — 购物车列表
```
Response:
{
  "code": 0,
  "data": {
    "items": [
      {
        "id": 1,
        "sku_id": 1,
        "product_id": 1,
        "product_title": "iPhone 16 Pro",
        "product_image": "...",
        "sku_spec": "白色 / 256GB",
        "price": 7999.00,
        "quantity": 2,
        "is_selected": true,
        "stock": 100                     // 实时库存（非快照）
      }
    ],
    "total_count": 3,                    // 总件数
    "selected_amount": 15998.00          // 选中商品总价
  }
}
```

### POST `/api/cart/items` — 加入购物车
```
Request: { "sku_id": 1, "quantity": 1 }
Logic:
  - 已存在同 SKU → 累加 quantity
  - 加入时快照 product_title / product_image / sku_spec / price 到 cart_items
```

### PUT `/api/cart/items/{sku_id}` — 修改数量
```
Request: { "quantity": 3 }
```

### PUT `/api/cart/items/{sku_id}/select` — 勾选/取消
```
Request: { "is_selected": false }
```

### DELETE `/api/cart/items/{sku_id}` — 移除
### DELETE `/api/cart/items` — 清空已勾选（或全部）

---

## 七、订单模块 `/api/orders` (需登录)

### POST `/api/orders` — 创建订单
```
Request:
{
  "address_id": 1,                     // 收货地址
  "cart_item_ids": [1, 3],             // 要结算的购物车项 ID（必须已勾选）
  "coupon_id": null,                    // 可选优惠券
  "user_remark": "请发顺丰"
}

Backend Logic:
  1. 验证券存 + 锁库存（SELECT ... FOR UPDATE）
  2. 固化地址快照 → orders
  3. 固化商品快照 → order_items
  4. 计算金额
  5. 创建支付记录（状态 pending）
  6. 清除已结算的购物车项

Response:
{
  "code": 0,
  "data": {
    "order_id": 1001,
    "order_no": "20260619120000123456",
    "pay_amount": 15998.00,
    "pay_expire_at": "2026-06-19T12:30:00Z",  // 30分钟后超时
    "pay_url": "/api/orders/1001/pay"          // 模拟支付入口
  }
}
```

### GET `/api/orders` — 订单列表
```
Query: ?status=paid&page=1&page_size=10

Response items:
{
  "id": 1001,
  "order_no": "20260619120000123456",
  "status": "pending_pay",
  "total_amount": 17998.00,
  "pay_amount": 15998.00,
  "receiver_name": "张三",
  "item_count": 2,                      // 商品种类数
  "created_at": "..."
}
```

### GET `/api/orders/{id}` — 订单详情
```
Response 含:
  - 基本信息 + 金额明细
  - 地址快照
  - order_items[]（商品快照）
  - payment（支付信息）
  - shipment（物流信息）
  - status_logs[]（状态变更日志）
```

### PUT `/api/orders/{id}/cancel` — 取消订单
```
限制: 只能取消 pending_pay 状态的订单
Logic: 状态 → cancelled, 恢复库存
```

### PUT `/api/orders/{id}/receive` — 确认收货
```
限制: 只能确认 shipped 状态的订单
Logic: shipped → received
```

### GET `/api/orders/{id}/status` — 获取订单状态（轮询用）

---

## 八、支付模块 `/api/payments` (需登录)

### POST `/api/orders/{id}/pay` — 模拟支付
```
Request:
{
  "pay_method": "mock"                  // 或 "alipay" / "wechat"
}

Response (模拟支付):
{
  "code": 0,
  "data": {
    "pay_no": "PAY20260619001",
    "pay_amount": 15998.00,
    "status": "success"
  }
}

真实支付预留:
  返回 { "pay_url": "https://..." } 跳转第三方
  或 { "qr_code": "..." } 扫码支付
```

### GET `/api/payments/{pay_no}` — 支付状态查询
### POST `/api/payments/callback` — 第三方支付回调 (无需认证，验签)

---

## 九、优惠券模块 `/api/coupons`

### GET `/api/coupons` — 可领取的优惠券列表
### POST `/api/coupons/{id}/claim` — 领取优惠券 (需登录)
### GET `/api/users/me/coupons` — 我的优惠券 (需登录)
```
Query: ?status=unused
```

---

## 十、AI 客服模块 `/api/chat` (需登录)

### POST `/api/chat/sessions` — 创建新会话
```
Request:
{
  "context_product_id": 1,              // 可选：当前浏览的商品
  "context_order_id": null              // 可选：当前查看的订单
}

Response:
{
  "code": 0,
  "data": {
    "session_id": "uuid",
    "title": "新对话",
    "created_at": "..."
  }
}
```

### GET `/api/chat/sessions` — 会话列表
### GET `/api/chat/sessions/{id}` — 会话详情（含消息列表）
### DELETE `/api/chat/sessions/{id}` — 删除会话

### POST `/api/chat/sessions/{id}/messages` — 发送消息 (SSE 流式)
```
Request:
{
  "content": "我的订单什么时候发货？"
}

Response: SSE 流式推送 (text/event-stream)

event: thinking
data: {"stage": "intent", "intent": "order_query", "agent": "order_agent"}

event: retrieving
data: {"stage": "rag", "sources_count": 3}

event: message
data: {"token": "您的"}

event: message
data: {"token": "订单"}

event: message
data: {"token": " #20260619..."}

event: done
data: {"message_id": 101, "agent_name": "order_agent", "intent": "order_query",
       "retrieved_chunks": [...], "prompt_tokens": 150, "completion_tokens": 80,
       "latency_ms": 1200}
```

### POST `/api/chat/sessions/{id}/rate` — 评价回复
```
Request: { "message_id": 101, "rating": 1, "feedback": "很有帮助" }
```

---

## 十一、管理后台 `/api/admin` (需管理员权限)

### 商品管理
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/admin/products` | 创建商品 |
| PUT | `/api/admin/products/{id}` | 编辑商品 |
| DELETE | `/api/admin/products/{id}` | 软删除商品 |
| PUT | `/api/admin/products/{id}/skus` | 管理 SKU |
| PUT | `/api/admin/products/{id}/on-sale` | 上下架 |

### 分类管理
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/admin/categories` | 创建分类 |
| PUT | `/api/admin/categories/{id}` | 编辑分类 |
| DELETE | `/api/admin/categories/{id}` | 删除分类 |

### 订单管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/admin/orders` | 全部订单 |
| PUT | `/api/admin/orders/{id}/ship` | 发货 |
| PUT | `/api/admin/orders/{id}/refund` | 退款处理 |

### 知识库管理
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/admin/knowledge/documents` | 上传文档 |
| PUT | `/api/admin/knowledge/documents/{id}` | 编辑文档 |
| DELETE | `/api/admin/knowledge/documents/{id}` | 删除文档 |
| POST | `/api/admin/knowledge/documents/{id}/reindex` | 重新分块+向量化 |

---

## 认证与鉴权策略

```
                      ┌─────────┐
                      │ 请求到达  │
                      └────┬────┘
                           │
                    ┌──────▼──────┐
                    │ 公开接口？   │──GET /products, /categories──→ 放行
                    └──────┬──────┘
                           │ 否
                    ┌──────▼──────┐
                    │ Bearer Token│
                    │ 在 Header？  │──没带──→ 401 "请先登录"
                    └──────┬──────┘
                           │ 有
                    ┌──────▼──────┐
                    │ 解析 JWT    │──过期/无效──→ 401 "Token无效"
                    └──────┬──────┘
                           │ 有效
                    ┌──────▼──────┐
                    │ 管理员接口？ │──是 + 非管理员──→ 403 "权限不足"
                    └──────┬──────┘
                           │
                           ▼
                        执行业务
```

### 权限分级
| 角色 | 标识 | 权限 |
|------|------|------|
| 游客 | 无 Token | 浏览商品、分类 |
| 普通用户 | `user` | 购物车、下单、评价、AI客服 |
| 管理员 | `admin` | 商品管理、订单管理、知识库 |

---

## 设计决策（已确认）

| # | 决策项 | 选择 | 说明 |
|---|--------|------|------|
| 1 | AI 对话通信 | **SSE 流式** | ChatGPT 式逐 Token 推送，实现简单 |
| 2 | 商品搜索 | **pg 全文检索** | tsvector + pg_trgm + pgvector 混合搜索 |
| 3 | 库存扣减 | **下单时锁库存** | `SELECT FOR UPDATE`，购物车不占库存 |
| 4 | 图片存储 | **本地磁盘** | 开发阶段 FastAPI 静态文件托管 |
| 5 | 管理后台 | **第一阶段就做** | 没有管理后台无法添加商品和知识库 |
