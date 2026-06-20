"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { apiFetch } from "@/lib/api";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";

interface CartItem {
  id: number;
  sku_id: number;
  product_id: number;
  product_title: string;
  product_image: string | null;
  sku_spec: string | null;
  price: number;
  quantity: number;
  is_selected: boolean;
  stock: number;
}

function imgUrl(p: string | null) {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

export default function CartPage() {
  const [items, setItems] = useState<CartItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedAmount, setSelectedAmount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState<Record<number, boolean>>({});

  const fetchCart = useCallback(async () => {
    const res = await apiFetch("/cart");
    if (res.code === 0) {
      setItems(res.data.items || []);
      setTotalCount(res.data.total_count || 0);
      setSelectedAmount(res.data.selected_amount || 0);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchCart();
  }, [fetchCart]);

  async function toggleSelect(skuId: number, selected: boolean) {
    setUpdating((s) => ({ ...s, [skuId]: true }));
    await apiFetch(`/cart/items/${skuId}/select`, {
      method: "PUT",
      body: JSON.stringify({ is_selected: selected }),
    });
    await fetchCart();
    setUpdating((s) => ({ ...s, [skuId]: false }));
  }

  async function updateQty(skuId: number, qty: number) {
    if (qty < 1) return;
    setUpdating((s) => ({ ...s, [skuId]: true }));
    await apiFetch(`/cart/items/${skuId}`, {
      method: "PUT",
      body: JSON.stringify({ quantity: qty }),
    });
    await fetchCart();
    setUpdating((s) => ({ ...s, [skuId]: false }));
  }

  async function removeItem(skuId: number) {
    setUpdating((s) => ({ ...s, [skuId]: true }));
    await apiFetch(`/cart/items/${skuId}`, { method: "DELETE" });
    await fetchCart();
    setUpdating((s) => ({ ...s, [skuId]: false }));
  }

  async function clearSelected() {
    await apiFetch("/cart/items", { method: "DELETE" });
    await fetchCart();
  }

  const allSelected = items.length > 0 && items.every((i) => i.is_selected);
  const selectedCount = items.filter((i) => i.is_selected).length;

  async function toggleAll() {
    const target = !allSelected;
    const ops = items.map((i) =>
      apiFetch(`/cart/items/${i.sku_id}/select`, {
        method: "PUT",
        body: JSON.stringify({ is_selected: target }),
      })
    );
    await Promise.all(ops);
    await fetchCart();
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <h1 className="text-2xl font-bold mb-6">购物车</h1>
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-28 rounded-lg" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">
          购物车
          {totalCount > 0 && (
            <span className="text-base font-normal text-muted-foreground ml-2">
              ({totalCount} 件)
            </span>
          )}
        </h1>
        {selectedCount > 0 && (
          <Button variant="ghost" size="sm" onClick={clearSelected}>
            清空已选 ({selectedCount})
          </Button>
        )}
      </div>

      {items.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-lg text-muted-foreground mb-4">购物车是空的</p>
          <Link href="/products">
            <Button>去逛逛</Button>
          </Link>
        </div>
      ) : (
        <>
          {/* Select All Bar */}
          <div className="flex items-center gap-3 mb-4 p-3 bg-accent/50 rounded-lg text-sm">
            <input
              type="checkbox"
              checked={allSelected}
              onChange={toggleAll}
              className="w-4 h-4"
            />
            <span>全选</span>
          </div>

          {/* Items */}
          <div className="space-y-4">
            {items.map((item) => (
              <Card
                key={item.id}
                className={`p-4 transition-opacity ${
                  updating[item.sku_id] ? "opacity-50" : ""
                }`}
              >
                <div className="flex gap-4">
                  {/* Checkbox */}
                  <div className="flex items-center">
                    <input
                      type="checkbox"
                      checked={item.is_selected}
                      onChange={() => toggleSelect(item.sku_id, !item.is_selected)}
                      className="w-4 h-4"
                    />
                  </div>

                  {/* Image */}
                  <Link href={`/products/${item.product_id}`} className="flex-shrink-0">
                    <div className="w-20 h-20 bg-accent rounded-md overflow-hidden">
                      {item.product_image ? (
                        <img
                          src={imgUrl(item.product_image)}
                          alt={item.product_title}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center text-muted-foreground text-xs">
                          暂无图
                        </div>
                      )}
                    </div>
                  </Link>

                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <Link
                      href={`/products/${item.product_id}`}
                      className="font-medium text-sm hover:text-primary line-clamp-2"
                    >
                      {item.product_title}
                    </Link>
                    {item.sku_spec && (
                      <p className="text-xs text-muted-foreground mt-1">{item.sku_spec}</p>
                    )}
                    <div className="flex items-center justify-between mt-2">
                      <span className="text-red-500 font-bold text-sm">
                        ¥{item.price.toFixed(2)}
                      </span>
                      {/* Quantity */}
                      <div className="flex items-center gap-1">
                        <Button
                          variant="outline"
                          size="sm"
                          className="h-7 w-7 p-0 text-xs"
                          disabled={item.quantity <= 1 || updating[item.sku_id]}
                          onClick={() => updateQty(item.sku_id, item.quantity - 1)}
                        >
                          -
                        </Button>
                        <span className="w-8 text-center text-sm">{item.quantity}</span>
                        <Button
                          variant="outline"
                          size="sm"
                          className="h-7 w-7 p-0 text-xs"
                          disabled={item.quantity >= item.stock || updating[item.sku_id]}
                          onClick={() => updateQty(item.sku_id, item.quantity + 1)}
                        >
                          +
                        </Button>
                        {/* Delete */}
                        <Button
                          variant="ghost"
                          size="sm"
                          className="h-7 w-7 p-0 text-muted-foreground hover:text-red-500 ml-2"
                          disabled={updating[item.sku_id]}
                          onClick={() => removeItem(item.sku_id)}
                        >
                          ✕
                        </Button>
                      </div>
                    </div>
                    {item.stock <= 5 && (
                      <p className="text-xs text-orange-500 mt-1">
                        仅剩 {item.stock} 件
                      </p>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>

          <Separator className="my-6" />

          {/* Bottom Bar */}
          <div className="flex items-center justify-between sticky bottom-0 bg-background py-4">
            <div className="text-sm text-muted-foreground">
              已选 <span className="font-bold text-foreground">{selectedCount}</span> 件
            </div>
            <div className="flex items-center gap-4">
              <div>
                <span className="text-xs text-muted-foreground">合计: </span>
                <span className="text-xl font-bold text-red-500">
                  ¥{selectedAmount.toFixed(2)}
                </span>
              </div>
              <Link href={selectedCount > 0 ? "/checkout" : "#"}>
                <Button size="lg" disabled={selectedCount === 0}>
                  去结算
                </Button>
              </Link>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
