"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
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

interface Address {
  id: number;
  receiver_name: string;
  receiver_phone: string;
  province: string;
  city: string;
  district: string;
  detail: string;
  address_tag: string | null;
  is_default: boolean;
}

function imgUrl(p: string | null) {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

export default function CheckoutPage() {
  const router = useRouter();

  const [items, setItems] = useState<CartItem[]>([]);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [selectedAddr, setSelectedAddr] = useState<Address | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [remark, setRemark] = useState("");

  // New address form
  const [newAddrOpen, setNewAddrOpen] = useState(false);
  const [newAddr, setNewAddr] = useState({
    receiver_name: "", receiver_phone: "",
    province: "", city: "", district: "", detail: "",
    is_default: false,
  });

  const fetchData = useCallback(async () => {
    setLoading(true);

    // 获取购物车
    const cart = await apiFetch("/cart");
    if (cart.code === 0) {
      const selected = (cart.data.items || []).filter((i: CartItem) => i.is_selected);
      setItems(selected);
    }

    // 获取地址
    const addr = await apiFetch("/users/me/addresses");
    if (addr.code === 0 && addr.data?.length > 0) {
      setAddresses(addr.data);
      const def = addr.data.find((a: Address) => a.is_default);
      setSelectedAddr(def || addr.data[0]);
    }

    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const totalAmount = items.reduce((sum, i) => sum + i.price * i.quantity, 0);
  const cartItemIds = items.map((i) => i.id);

  async function submitOrder() {
    if (!selectedAddr) return;
    setSubmitting(true);

    const res = await apiFetch("/orders", {
      method: "POST",
      body: JSON.stringify({
        address_id: selectedAddr.id,
        cart_item_ids: cartItemIds,
        user_remark: remark,
      }),
    });
    setSubmitting(false);

    if (res.code === 0) {
      router.push(`/orders/${res.data.order_id}`);
    } else {
      alert(res.message || "下单失败");
    }
  }

  async function handleAddAddress() {
    const res = await apiFetch("/users/me/addresses", {
      method: "POST",
      body: JSON.stringify(newAddr),
    });
    if (res.code === 0) {
      await fetchData();
      setNewAddrOpen(false);
      setNewAddr({
        receiver_name: "", receiver_phone: "",
        province: "", city: "", district: "", detail: "",
        is_default: false,
      });
    } else {
      alert(res.message || "添加地址失败");
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <h1 className="text-2xl font-bold mb-6">确认订单</h1>
        <Skeleton className="h-32 mb-4" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl text-center">
        <p className="text-lg text-muted-foreground mb-4">没有待结算的商品</p>
        <Link href="/cart"><Button>返回购物车</Button></Link>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl">
      <h1 className="text-2xl font-bold mb-6">确认订单</h1>

      {/* === Address Section === */}
      <section className="mb-6">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-medium">收货地址</h2>
          <Dialog open={newAddrOpen} onOpenChange={setNewAddrOpen}>
            <DialogTrigger className="inline-flex items-center justify-center rounded-md border px-3 py-1.5 text-sm font-medium hover:bg-accent transition-colors">
              + 新增地址
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>新增地址</DialogTitle>
              </DialogHeader>
              <div className="space-y-3 mt-4">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <Label>收货人</Label>
                    <Input
                      value={newAddr.receiver_name}
                      onChange={(e) => setNewAddr({ ...newAddr, receiver_name: e.target.value })}
                    />
                  </div>
                  <div>
                    <Label>手机号</Label>
                    <Input
                      value={newAddr.receiver_phone}
                      onChange={(e) => setNewAddr({ ...newAddr, receiver_phone: e.target.value })}
                    />
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <Label>省</Label>
                    <Input value={newAddr.province} onChange={(e) => setNewAddr({ ...newAddr, province: e.target.value })} />
                  </div>
                  <div>
                    <Label>市</Label>
                    <Input value={newAddr.city} onChange={(e) => setNewAddr({ ...newAddr, city: e.target.value })} />
                  </div>
                  <div>
                    <Label>区</Label>
                    <Input value={newAddr.district} onChange={(e) => setNewAddr({ ...newAddr, district: e.target.value })} />
                  </div>
                </div>
                <div>
                  <Label>详细地址</Label>
                  <Input value={newAddr.detail} onChange={(e) => setNewAddr({ ...newAddr, detail: e.target.value })} />
                </div>
                <Button className="w-full" onClick={handleAddAddress}>保存地址</Button>
              </div>
            </DialogContent>
          </Dialog>
        </div>

        {addresses.length === 0 ? (
          <Card className="p-4 text-center text-muted-foreground">
            <p className="mb-2">暂无收货地址</p>
            <Button variant="outline" size="sm" onClick={() => setNewAddrOpen(true)}>
              添加地址
            </Button>
          </Card>
        ) : (
          <div className="space-y-2">
            {addresses.map((addr) => (
              <Card
                key={addr.id}
                className={`p-4 cursor-pointer transition-colors border-2 ${
                  selectedAddr?.id === addr.id
                    ? "border-primary bg-primary/5"
                    : "border-transparent"
                }`}
                onClick={() => setSelectedAddr(addr)}
              >
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-medium">
                      {addr.receiver_name}
                      <span className="text-muted-foreground ml-2 text-sm">{addr.receiver_phone}</span>
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">
                      {addr.province} {addr.city} {addr.district} {addr.detail}
                    </p>
                  </div>
                  <div className="flex gap-2 flex-shrink-0">
                    {addr.is_default && (
                      <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded">默认</span>
                    )}
                    {addr.address_tag && (
                      <span className="text-xs bg-accent px-2 py-0.5 rounded">{addr.address_tag}</span>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </section>

      <Separator />

      {/* === Order Items === */}
      <section className="my-6">
        <h2 className="text-lg font-medium mb-3">商品清单 ({items.length} 种)</h2>
        <div className="space-y-3">
          {items.map((item) => (
            <div key={item.id} className="flex gap-4 p-3 bg-accent/30 rounded-lg">
              <div className="w-16 h-16 bg-accent rounded-md overflow-hidden flex-shrink-0">
                {item.product_image ? (
                  <img src={imgUrl(item.product_image)} alt="" className="w-full h-full object-cover" />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-xs text-muted-foreground">无图</div>
                )}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium line-clamp-1">{item.product_title}</p>
                {item.sku_spec && (
                  <p className="text-xs text-muted-foreground">{item.sku_spec}</p>
                )}
                <div className="flex items-center justify-between mt-1">
                  <span className="text-sm text-red-500">¥{item.price.toFixed(2)} × {item.quantity}</span>
                  <span className="text-sm font-medium">
                    ¥{(item.price * item.quantity).toFixed(2)}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <Separator />

      {/* === Remark === */}
      <section className="my-6">
        <Label className="text-sm mb-2 block">订单备注（选填）</Label>
        <Input
          placeholder="如：请发顺丰快递"
          value={remark}
          onChange={(e) => setRemark(e.target.value)}
        />
      </section>

      {/* === Bottom Bar === */}
      <div className="sticky bottom-0 bg-background border-t pt-4 pb-2 mt-6">
        <div className="flex items-center justify-between">
          <div className="text-sm text-muted-foreground">
            <p>共 {items.reduce((s, i) => s + i.quantity, 0)} 件</p>
            <p className="text-xs">应付金额</p>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-2xl font-bold text-red-500">¥{totalAmount.toFixed(2)}</span>
            <Button
              size="lg"
              disabled={!selectedAddr || submitting}
              onClick={submitOrder}
            >
              {submitting ? "提交中..." : "提交订单"}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
