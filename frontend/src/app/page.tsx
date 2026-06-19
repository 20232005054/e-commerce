import Link from "next/link";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

async function getBackendStatus() {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
    if (!res.ok) throw new Error("Backend not ready");
    return await res.json();
  } catch {
    return null;
  }
}

export default async function HomePage() {
  const status = await getBackendStatus();

  return (
    <div className="container mx-auto px-4 py-16">
      {/* Hero */}
      <section className="text-center mb-16">
        <h1 className="text-4xl font-extrabold tracking-tight mb-4">
          欢迎来到 <span className="text-primary">AI</span> 商城
        </h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto mb-8">
          新一代智能电商平台，集成 RAG 检索增强与多 Agent 智能客服，
          为您提供前所未有的购物体验
        </p>
        <div className="flex gap-4 justify-center">
          <Link
            href="/products"
            className="inline-flex items-center justify-center rounded-md bg-primary px-6 py-3 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
          >
            开始购物
          </Link>
          <Link
            href="/chat"
            className="inline-flex items-center justify-center rounded-md border px-6 py-3 text-sm font-medium hover:bg-accent transition-colors"
          >
            AI 客服
          </Link>
        </div>
      </section>

      {/* Backend Status */}
      <section className="max-w-md mx-auto mb-16">
        <div className="rounded-lg border p-4">
          <div className="flex items-center gap-2 mb-2">
            <div
              className={`w-3 h-3 rounded-full ${
                status ? "bg-green-500" : "bg-red-500"
              }`}
            />
            <span className="font-medium">后端服务状态</span>
          </div>
          {status ? (
            <div className="text-sm text-muted-foreground space-y-1">
              <p>应用: {status.app}</p>
              <p>版本: {status.version}</p>
              <p className="text-green-600">正常连接</p>
            </div>
          ) : (
            <p className="text-sm text-red-600">无法连接后端服务</p>
          )}
        </div>
      </section>

      {/* Features */}
      <section className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
        <div className="rounded-lg border p-6">
          <h3 className="font-semibold mb-2">🧠 AI 智能客服</h3>
          <p className="text-sm text-muted-foreground">
            LangGraph 多 Agent 架构，智能路由 + RAG 知识库，精准回答商品、订单、售后问题
          </p>
        </div>
        <div className="rounded-lg border p-6">
          <h3 className="font-semibold mb-2">⚡ 高性能架构</h3>
          <p className="text-sm text-muted-foreground">
            FastAPI 异步后端 + PostgreSQL 17 pgvector 向量检索，全链路毫秒级响应
          </p>
        </div>
        <div className="rounded-lg border p-6">
          <h3 className="font-semibold mb-2">🛒 完整电商体验</h3>
          <p className="text-sm text-muted-foreground">
            商品浏览、购物车、订单管理、收藏夹、优惠券，全功能覆盖
          </p>
        </div>
      </section>
    </div>
  );
}
