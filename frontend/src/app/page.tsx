import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";

interface ProductCard {
  id: number; title: string; subtitle: string | null; main_image: string | null;
  min_price: number; max_price: number; category_name: string;
  sales_count: number; avg_rating: number; is_new: boolean;
}
interface CatNode { id: number; name: string; slug: string; icon_url: string | null; children: CatNode[]; }

function imgUrl(p: string | null): string {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

async function getHotProducts(): Promise<ProductCard[]> {
  try {
    const r = await fetch(`${API_URL}/products/hot?page_size=8`, { cache: "no-store" });
    const d = await r.json();
    return d.data || [];
  } catch { return []; }
}

async function getNewProducts(): Promise<ProductCard[]> {
  try {
    const r = await fetch(`${API_URL}/products/new?page_size=4`, { cache: "no-store" });
    const d = await r.json();
    return d.data || [];
  } catch { return []; }
}

async function getCategories(): Promise<CatNode[]> {
  try {
    const r = await fetch(`${API_URL}/categories?level=1`, { cache: "no-store" });
    const d = await r.json();
    return d.data || [];
  } catch { return []; }
}

function ProductCardView({ p }: { p: ProductCard }) {
  return (
    <Link href={`/products/${p.id}`}>
      <Card className="hover:shadow-lg transition-shadow h-full cursor-pointer group">
        <CardContent className="p-3">
          <div className="aspect-square bg-accent rounded-lg mb-3 flex items-center justify-center overflow-hidden">
            {p.main_image ? (
              <img src={imgUrl(p.main_image)} alt={p.title} className="w-full h-full object-cover group-hover:scale-105 transition-transform" />
            ) : <span className="text-muted-foreground text-xs">暂无图片</span>}
          </div>
          <h3 className="font-medium text-sm line-clamp-2 mb-1 group-hover:text-primary">{p.title}</h3>
          <div className="flex items-center gap-1">
            <span className="text-base font-bold text-red-500">¥{p.min_price}</span>
            {p.max_price > p.min_price && <span className="text-xs text-muted-foreground">- ¥{p.max_price}</span>}
          </div>
          <div className="flex items-center gap-2 text-xs text-muted-foreground mt-1">
            {p.is_new && <Badge variant="secondary" className="text-xs">新品</Badge>}
            <span>已售 {p.sales_count}</span>
            {p.avg_rating > 0 && <span>★ {p.avg_rating}</span>}
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

export default async function HomePage() {
  const [hot, newProducts, cats] = await Promise.all([
    getHotProducts(), getNewProducts(), getCategories(),
  ]);

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Hero */}
      <section className="text-center mb-12">
        <h1 className="text-4xl font-extrabold tracking-tight mb-4">
          欢迎来到 <span className="text-primary">AI</span> 商城
        </h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto mb-8">
          新一代智能电商平台，集成 RAG 检索增强与多 Agent 智能客服
        </p>
        <div className="flex gap-4 justify-center">
          <Link href="/products" className="inline-flex items-center justify-center rounded-md bg-primary px-6 py-3 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors">开始购物</Link>
          <Link href="/chat" className="inline-flex items-center justify-center rounded-md border px-6 py-3 text-sm font-medium hover:bg-accent transition-colors">AI 客服</Link>
        </div>
      </section>

      {/* Category Quick Entry */}
      {cats.length > 0 && (
        <section className="mb-12">
          <h2 className="text-xl font-bold mb-4">商品分类</h2>
          <div className="grid grid-cols-4 md:grid-cols-8 gap-3">
            {cats.map(c => (
              <Link key={c.id} href={`/products?category=${c.slug}`}
                className="flex flex-col items-center p-3 rounded-lg border hover:bg-accent transition-colors">
                <span className="text-2xl mb-1">{c.icon_url ? <img src={imgUrl(c.icon_url)} alt="" className="w-8 h-8" /> : "📦"}</span>
                <span className="text-xs text-center">{c.name}</span>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Hot Products */}
      {hot.length > 0 && (
        <section className="mb-12">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold">🔥 热销商品</h2>
            <Link href="/products?sort=sales_count&order=desc" className="text-sm text-primary hover:underline">查看更多 →</Link>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {hot.map(p => <ProductCardView key={p.id} p={p} />)}
          </div>
        </section>
      )}

      {/* New Products */}
      {newProducts.length > 0 && (
        <section className="mb-12">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold">✨ 新品推荐</h2>
            <Link href="/products?is_new=true" className="text-sm text-primary hover:underline">查看更多 →</Link>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {newProducts.map(p => <ProductCardView key={p.id} p={p} />)}
          </div>
        </section>
      )}
    </div>
  );
}
