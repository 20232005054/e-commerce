"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { apiFetch } from "@/lib/api";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";
function imgUrl(p: string | null): string {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

interface ProductItem {
  id: number; title: string; subtitle: string | null; main_image: string | null;
  min_price: number; max_price: number; category_name: string;
  brand_name: string | null; sales_count: number; avg_rating: number; is_new: boolean;
}

interface BrandItem { id: number; name: string; }

const SORT_OPTIONS = [
  { value: "created_at-desc", label: "最新" },
  { value: "sales_count-desc", label: "销量最高" },
  { value: "min_price-asc", label: "价格从低到高" },
  { value: "min_price-desc", label: "价格从高到低" },
  { value: "avg_rating-desc", label: "评分最高" },
];

export function ProductListInner() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const categorySlug = searchParams.get("category") || "";
  const [categoryName, setCategoryName] = useState("");

  const [keyword, setKeyword] = useState(searchParams.get("keyword") || "");
  const [sortValue, setSortValue] = useState<string>(searchParams.get("sort") || "created_at-desc");
  const [brandId, setBrandId] = useState(searchParams.get("brand_id") || "");
  const [minPrice, setMinPrice] = useState(searchParams.get("min_price") || "");
  const [maxPrice, setMaxPrice] = useState(searchParams.get("max_price") || "");
  const [isNew, setIsNew] = useState(searchParams.get("is_new") === "true");
  const [products, setProducts] = useState<ProductItem[]>([]);
  const [brands, setBrands] = useState<BrandItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(Number(searchParams.get("page")) || 1);
  const [loading, setLoading] = useState(true);
  const pageSize = 20;

  // resolve category slug → name
  useEffect(() => {
    if (!categorySlug) return;
    apiFetch(`/categories/${categorySlug}`).then((res) => {
      if (res.code === 0) setCategoryName(res.data.name);
      else setCategoryName(categorySlug);
    });
  }, [categorySlug]);

  // load brand list
  useEffect(() => { apiFetch("/brands").then(res => { if (res.code === 0) setBrands(res.data || []); }); }, []);

  const fetchProducts = useCallback(async () => {
    setLoading(true);
    const [sort, order] = sortValue.split("-");
    const params = new URLSearchParams();
    if (keyword) params.set("keyword", keyword);
    if (categorySlug) params.set("category", categorySlug);
    if (brandId) params.set("brand_id", brandId);
    if (minPrice) params.set("min_price", minPrice);
    if (maxPrice) params.set("max_price", maxPrice);
    if (isNew) params.set("is_new", "true");
    params.set("sort", sort);
    params.set("order", order);
    params.set("page", String(page));
    params.set("page_size", String(pageSize));
    router.replace(`/products?${params.toString()}`, { scroll: false });
    const res = await apiFetch(`/products?${params.toString()}`);
    setProducts(res.data?.items || []);
    setTotal(res.data?.total || 0);
    setLoading(false);
  }, [keyword, categorySlug, brandId, minPrice, maxPrice, isNew, sortValue, page, router]);

  useEffect(() => { fetchProducts(); }, [fetchProducts]);

  function handleSearch() { setPage(1); fetchProducts(); }

  const totalPages = Math.ceil(total / pageSize);

  // collect active filters
  const activeFilters: string[] = [];
  if (brandId) activeFilters.push(`品牌: ${brands.find(b => String(b.id) === brandId)?.name || brandId}`);
  if (isNew) activeFilters.push("新品");
  if (minPrice) activeFilters.push(`≥¥${minPrice}`);
  if (maxPrice) activeFilters.push(`≤¥${maxPrice}`);
  if (keyword) activeFilters.push(`"${keyword}"`);

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Breadcrumb */}
      <nav className="text-sm text-muted-foreground mb-6">
        <Link href="/" className="hover:text-primary">首页</Link>
        <span className="mx-2">/</span>
        {categoryName ? (
          <span className="text-foreground font-medium">{categoryName}</span>
        ) : (
          <span className="text-foreground font-medium">全部商品</span>
        )}
      </nav>

      {/* Search + Sort Bar */}
      <div className="flex flex-col sm:flex-row gap-4 mb-4">
        <div className="flex gap-2 flex-1">
          <Input placeholder="搜索商品..." value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") handleSearch(); }}
            className="max-w-md" />
          <Button onClick={handleSearch} disabled={loading}>
            {loading ? "搜索中..." : "搜索"}
          </Button>
        </div>
        <Select value={sortValue} onValueChange={(v) => { setSortValue(v ?? "created_at-desc"); setPage(1); }}>
          <SelectTrigger className="w-[180px]"><SelectValue placeholder="排序方式" /></SelectTrigger>
          <SelectContent>{SORT_OPTIONS.map(o => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}</SelectContent>
        </Select>
      </div>

      {/* Filter Panel */}
      <div className="flex flex-wrap items-center gap-3 mb-6 p-3 bg-accent/30 rounded-lg text-sm">
        <span className="text-muted-foreground text-xs">筛选:</span>
        <Select value={brandId} onValueChange={(v) => { setBrandId(v === "all" ? "" : v); setPage(1); }}>
          <SelectTrigger className="w-[130px] h-8 text-xs"><SelectValue placeholder="品牌" /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">全部品牌</SelectItem>
            {brands.map(b => <SelectItem key={b.id} value={String(b.id)}>{b.name}</SelectItem>)}
          </SelectContent>
        </Select>
        <Input type="number" placeholder="最低价" value={minPrice}
          onChange={e => { setMinPrice(e.target.value); setPage(1); }}
          className="w-20 h-8 text-xs" />
        <span className="text-muted-foreground">-</span>
        <Input type="number" placeholder="最高价" value={maxPrice}
          onChange={e => { setMaxPrice(e.target.value); setPage(1); }}
          className="w-20 h-8 text-xs" />
        <label className="flex items-center gap-1 text-xs cursor-pointer">
          <input type="checkbox" checked={isNew} onChange={e => { setIsNew(e.target.checked); setPage(1); }} className="w-4 h-4" />
          仅看新品
        </label>
        {activeFilters.length > 0 && (
          <Button variant="ghost" size="sm" className="text-xs ml-auto"
            onClick={() => { setBrandId(""); setMinPrice(""); setMaxPrice(""); setIsNew(false); setKeyword(""); setPage(1); }}>
            清除筛选
          </Button>
        )}
      </div>

      {/* Active Filters */}
      {activeFilters.length > 0 && (
        <div className="flex items-center gap-2 mb-4 text-xs text-muted-foreground">
          <span>{total} 件结果</span>
          {activeFilters.map((f, i) => <Badge key={i} variant="secondary" className="text-xs">{f}</Badge>)}
        </div>
      )}

      {/* Product Grid */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
          {Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} className="h-72 rounded-lg" />)}
        </div>
      ) : products.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          <p className="text-lg mb-2">{categoryName ? `${categoryName} 分类暂无商品` : "暂无商品"}</p>
          <p className="text-sm">试试清除筛选条件或浏览其他分类</p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
            {products.map((p) => (
              <Link key={p.id} href={`/products/${p.id}`}>
                <Card className="hover:shadow-lg transition-shadow h-full cursor-pointer group">
                  <CardContent className="p-4">
                    <div className="aspect-square bg-accent rounded-lg mb-4 flex items-center justify-center overflow-hidden">
                      {p.main_image ? (
                        <img src={imgUrl(p.main_image)} alt={p.title} className="w-full h-full object-cover group-hover:scale-105 transition-transform" />
                      ) : <span className="text-muted-foreground text-sm">暂无图片</span>}
                    </div>
                    <h3 className="font-medium text-sm line-clamp-2 mb-1 group-hover:text-primary transition-colors">{p.title}</h3>
                    {p.subtitle && <p className="text-xs text-muted-foreground line-clamp-1 mb-2">{p.subtitle}</p>}
                    <div className="flex items-baseline gap-1 mb-2">
                      <span className="text-lg font-bold text-red-500">¥{p.min_price}</span>
                      {p.max_price > p.min_price && <span className="text-sm text-muted-foreground">- ¥{p.max_price}</span>}
                    </div>
                    <div className="flex items-center gap-2 text-xs text-muted-foreground">
                      {p.is_new && <Badge variant="secondary">新品</Badge>}
                      <span>已售 {p.sales_count}</span>
                      {p.avg_rating > 0 && <span>★ {p.avg_rating}</span>}
                    </div>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
          {totalPages > 1 && (
            <div className="flex justify-center items-center gap-2 mt-8">
              <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>上一页</Button>
              <span className="text-sm text-muted-foreground px-4">第 {page} / {totalPages} 页（共 {total} 件）</span>
              <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => setPage(p => p + 1)}>下一页</Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
