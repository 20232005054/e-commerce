# 电商 + AI 智能客服综合平台

## 项目概述
前后端分离的综合电商平台，集成 **RAG 检索增强 + LangGraph 多 Agent 架构**的 AI 智能客服。

## 技术栈

| 层面 | 选型 | 说明 |
|------|------|------|
| 后端运行时 | Python 3.11.9 | 虚拟环境 `py11/` |
| 后端框架 | FastAPI 0.137 | 异步原生，Pydantic 校验 |
| LLM | DeepSeek API | OpenAI SDK 兼容 |
| 嵌入模型 | 阿里云 DashScope text-embedding-v3 | 512 维 |
| 数据库 | PostgreSQL 17 + pgvector | 本地 localhost:5432 |
| 缓存 | Redis | 本地 localhost:6379 |
| AI 框架 | LangGraph 1.2.6 | 多 Agent 编排 |
| 前端 | Next.js 16 + shadcn/ui | localhost:3000 |

## 项目结构

```
e-commerce/
├── py11/                          # Python 3.11 虚拟环境 (gitignore)
├── backend/                       # FastAPI 后端
│   ├── .env                       # 环境变量 (gitignore)
│   ├── requirements.txt
│   └── app/
│       ├── main.py                # 入口：CORS + Health Check
│       ├── core/                  # 配置 / DB / Redis
│       │   ├── config.py          #   pydantic-settings 统一配置
│       │   ├── database.py        #   asyncpg 异步引擎 + 会话池
│       │   └── redis.py           #   Redis 连接管理
│       ├── db/                    # 数据库
│       │   ├── init.sql           #   26 张表完整建表脚本
│       │   └── DATABASE_DESIGN.md #   设计文档
│       ├── api/                   # API 路由 (待开发)
│       ├── models/                # SQLAlchemy ORM (待开发)
│       ├── services/              # 业务逻辑 (待开发)
│       ├── schemas/               # Pydantic 校验 (待开发)
│       ├── rag/                   # RAG 管道 (待开发)
│       └── agents/                # LangGraph Agent (待开发)
├── frontend/                      # Next.js 16 前端
│   ├── .env.local                 # NEXT_PUBLIC_API_URL (gitignore)
│   └── src/
│       ├── app/
│       │   ├── layout.tsx         # 根布局（导航栏 + 页脚）
│       │   └── page.tsx           # 首页（后端状态卡片）
│       └── components/
│           ├── layout/main-nav.tsx # 顶部导航组件
│           └── ui/                # shadcn/ui 组件库
└── .gitignore
```

## 快速启动

### 前提
- PostgreSQL 17 (localhost:5432, 已建 `ecommerce` 库)
- Redis (localhost:6379)
- Python 3.11 (`D:\python3.11.9\python.exe`)
- Node.js

### 1. 初始化数据库
```bash
PGPASSWORD=123456 psql -U postgres -h localhost -p 5432 -d ecommerce -f backend/app/db/init.sql
```

### 2. 后端
```bash
cd backend
source ../py11/Scripts/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# → http://localhost:8000/api/health
```

### 3. 前端
```bash
cd frontend
npm run dev -- -p 3000
# → http://localhost:3000
```

### 4. 配置 API Key
编辑 `backend/.env`:
```env
DEEPSEEK_API_KEY=你的key
DASHSCOPE_API_KEY=你的key
```

## 数据库设计

### 核心原则
1. **快照冗余** — 订单固化地址/商品名/价格
2. **计数器缓存** — 评论数/销量/评分冗余在 products 表
3. **分类路径** — `categories.path` 存祖先链 `"1/5/12"`
4. **软删除** — `deleted_at` + 部分索引
5. **JSONB** — 半结构化数据

### 订单状态机
```
pending_pay → paid → shipped → received → completed
pending_pay → cancelled
paid → refunding → refunded
received → returning → returned
```

### 设计决策
| # | 决策 | 选择 | 原因 |
|---|------|------|------|
| 1 | 嵌入维度 | 512 | 精度/性能平衡 |
| 2 | 分类层级 | 3级 | 电商够用 |
| 3 | 评价权限 | 必须购买 | `order_id NOT NULL` |
| 4 | 支付 | 第一阶段模拟 | 预留 `third_party_*` 字段 |
| 5 | 购物车 | DB + Redis 双写 | Redis 热读，DB 防丢 |

## 开发进度

| 阶段 | 状态 |
|------|------|
| 技术选型 | ✅ 完成 |
| 数据库 Schema 设计 | ✅ 完成 |
| 项目脚手架搭建 | ✅ 完成 |
| 电商核心 API (用户/商品/订单) | ⬜ 下一步 |
| 电商核心前端 | ⬜ 待开始 |
| RAG 知识库管道 | ⬜ 待开始 |
| LangGraph 多 Agent | ⬜ 待开始 |
| AI 客服前端集成 | ⬜ 待开始 |
| 测试/优化/部署 | ⬜ 待开始 |
