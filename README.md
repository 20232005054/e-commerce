# 🛒 AI 电商智能客服平台

前后端分离的综合电商平台，集成 **RAG 检索增强生成 + LangGraph 多 Agent 架构** 的 AI 智能客服系统。

## 技术栈

| 层面 | 技术 | 版本 |
|------|------|------|
| **后端** | Python + FastAPI | 3.11 / 0.137 |
| **前端** | Next.js + shadcn/ui | 16 / Latest |
| **数据库** | PostgreSQL + pgvector | 17 |
| **缓存** | Redis | 7.x |
| **LLM** | DeepSeek API | deepseek-chat |
| **嵌入模型** | 阿里云 DashScope | text-embedding-v3 (512维) |
| **AI 框架** | LangGraph | 1.2.6 |

## 项目结构

```
e-commerce/
├── backend/                   # FastAPI 后端
│   ├── app/
│   │   ├── main.py            # 应用入口
│   │   ├── core/              # 配置 / 数据库 / Redis
│   │   ├── db/                # 数据库脚本与设计文档
│   │   ├── api/               # REST API 路由
│   │   ├── models/            # SQLAlchemy ORM
│   │   ├── services/          # 业务逻辑层
│   │   ├── schemas/           # Pydantic 数据模型
│   │   ├── rag/               # RAG 检索增强管道
│   │   └── agents/            # LangGraph 多 Agent
│   └── requirements.txt
├── frontend/                  # Next.js 16 前端
│   └── src/
│       ├── app/               # 页面路由
│       └── components/        # UI 组件
│           ├── layout/        # 布局组件
│           └── ui/            # shadcn/ui 组件库
└── CLAUDE.md                  # AI 开发指南
```

## 快速启动

### 前提条件

- **Python 3.11** — 需要安装并可用
- **PostgreSQL 17** — 已安装 pgvector 扩展，运行在 `localhost:5432`
- **Redis** — 运行在 `localhost:6379`
- **Node.js** — 前端开发环境

### 1. 创建 Python 虚拟环境

```bash
# 使用你本地的 Python 路径
python3.11 -m venv py11

# 激活虚拟环境 (Windows Git Bash)
source py11/Scripts/activate

# 安装依赖
pip install -r backend/requirements.txt
```

### 2. 初始化数据库

```bash
# 创建数据库
createdb -U postgres ecommerce

# 执行建表脚本
psql -U postgres -d ecommerce -f backend/app/db/init.sql
```

### 3. 配置环境变量

```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入以下关键配置：
#   - POSTGRES_PASSWORD
#   - DEEPSEEK_API_KEY
#   - DASHSCOPE_API_KEY
```

### 4. 启动后端

```bash
cd backend
source ../py11/Scripts/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000/docs 查看 Swagger API 文档。

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev -- -p 3000
```

访问 http://localhost:3000 查看前端页面。

## 数据库设计

### 核心原则

- **快照冗余** — 订单创建时固化地址、商品名和价格，防止历史数据被污染
- **计数器缓存** — 评论数、销量、评分直接冗余在 `products` 表，避免高频 COUNT 查询
- **路径冗余** — 分类表存储 `"1/5/12"` 格式的祖先路径，避免递归 CTE
- **软删除** — 核心实体统一 `deleted_at` 字段 + 部分索引优化
- **JSONB** — 半结构化数据（规格参数、检索日志、Agent 执行状态）

### 订单状态机

```mermaid
stateDiagram-v2
    [*] --> pending_pay: 创建订单
    pending_pay --> paid: 支付成功
    pending_pay --> cancelled: 取消/超时
    paid --> shipped: 发货
    shipped --> received: 确认收货
    received --> completed: 自动完成
    received --> returning: 申请退货
    returning --> returned: 退货完成
    paid --> refunding: 申请退款
    refunding --> refunded: 退款完成
```

### 表结构总览（26 张表）

| 模块 | 表名 | 说明 |
|------|------|------|
| 用户 | `users`, `user_addresses`, `user_favorites` | 账户 + 地址 + 收藏 |
| 商品 | `categories`, `brands`, `products`, `product_images`, `product_skus`, `product_attrs`, `product_reviews` | 完整商品体系 |
| 交易 | `cart_items`, `orders`, `order_items`, `order_status_logs`, `payments`, `shipments` | 购物车 + 订单 + 支付 |
| 营销 | `coupons`, `user_coupons` | 优惠券 |
| AI | `knowledge_categories`, `knowledge_documents`, `knowledge_chunks`, `knowledge_retrieval_logs`, `chat_sessions`, `chat_messages`, `agent_execution_logs` | RAG + 对话 + 监控 |
| 系统 | `system_logs` | 操作日志 |

详细设计文档：[DATABASE_DESIGN.md](backend/app/db/DATABASE_DESIGN.md)

## API 文档

启动后端后访问：
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 当前可用端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |

## AI 智能客服架构

```
用户消息
    │
    ▼
┌─────────────────┐
│  Router Agent   │ ← 意图识别 & 路由分发
│  (Supervisor)   │
└───────┬─────────┘
        │
  ┌─────┼─────┬────────┐
  ▼     ▼     ▼        ▼
┌─────┐┌─────┐┌─────┐┌─────┐
│商品  ││订单  ││售后  ││FAQ  │
│Agent││Agent││Agent││Agent│
└──┬──┘└──┬──┘└──┬──┘└──┬──┘
   │      │      │       │
   └──────┴──────┴───────┘
          │
          ▼
    ┌────────────┐
    │ RAG 检索层  │ ← pgvector 向量搜索
    └─────┬──────┘
          ▼
    ┌────────────┐
    │ LLM 合成   │ ← DeepSeek 生成回复
    └────────────┘
```

## 开发阶段

- [x] 技术选型与架构设计
- [x] 数据库 Schema 设计
- [x] 项目脚手架搭建
- [ ] 电商核心 API（用户 / 商品 / 订单）
- [ ] 电商核心前端页面
- [ ] RAG 知识库管道
- [ ] LangGraph 多 Agent 系统
- [ ] AI 客服前端集成
- [ ] 测试、优化、部署

## License

MIT
