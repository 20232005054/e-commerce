"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";

interface FavItem {
  id: number;
  product_id: number;
  product_title: string;
  product_image: string | null;
  min_price: number;
  created_at: string;
}

function imgUrl(p: string | null): string {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

export default function FavoritesPage() {
  const [items, setItems] = useState<FavItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [removing, setRemoving] = useState<Set<number>>(new Set());

  const fetchData = useCallback(async () => {
    const res = await apiFetch("/favorites");
    if (res.code === 0) setItems(res.data || []);
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  async function remove(productId: number) {
    setRemoving((s) => new Set(s).add(productId));
    await apiFetch(`/favorites/${productId}`, { method: "DELETE" });
    await fetchData();
    setRemoving((s) => {
      const next = new Set(s);
      next.delete(productId);
      return next;
    });
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold mb-6">我的收藏</h1>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-64 rounded-lg" />)}
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-6">我的收藏</h1>

      {items.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-lg text-muted-foreground mb-4">暂无收藏</p>
          <Link href="/products"><Button>去逛逛</Button></Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
          {items.map((item) => (
            <Card key={item.id} className="group relative">
              <CardContent className="p-4">
                {/* Image */}
                <Link href={`/products/${item.product_id}`}>
                  <div className="aspect-square bg-accent rounded-lg mb-3 overflow-hidden">
                    {item.product_image ? (
                      <img
                        src={imgUrl(item.product_image)}
                        alt={item.product_title}
                        className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-muted-foreground text-sm">
                        暂无图片
                      </div>
                    )}
                  </div>
                </Link>

                {/* Title */}
                <Link
                  href={`/products/${item.product_id}`}
                  className="font-medium text-sm line-clamp-2 hover:text-primary"
                >
                  {item.product_title}
                </Link>

                {/* Price */}
                <p className="text-red-500 font-bold mt-1">¥{item.min_price}</p>

                {/* Remove Button */}
                <Button
                  variant="ghost"
                  size="sm"
                  className="absolute top-2 right-2 text-muted-foreground hover:text-red-500"
                  disabled={removing.has(item.product_id)}
                  onClick={() => remove(item.product_id)}
                >
                  {removing.has(item.product_id) ? "..." : "❤️"}
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
