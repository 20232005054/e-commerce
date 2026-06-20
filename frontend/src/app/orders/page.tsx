"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";

interface OrderItem {
  id: number;
  order_no: string;
  status: string;
  total_amount: number;
  pay_amount: number;
  receiver_name: string;
  item_count: number;
  created_at: string;
}

const STATUS_MAP: Record<string, { label: string; variant: "default" | "secondary" | "outline" | "destructive" }> = {
  pending_pay: { label: "待付款", variant: "secondary" },
  paid: { label: "已付款", variant: "default" },
  shipped: { label: "已发货", variant: "default" },
  received: { label: "已收货", variant: "outline" },
  completed: { label: "已完成", variant: "outline" },
  cancelled: { label: "已取消", variant: "destructive" },
  refunded: { label: "已退款", variant: "destructive" },
  returning: { label: "退货中", variant: "secondary" },
  returned: { label: "已退货", variant: "outline" },
};

export default function OrdersPage() {
  const [orders, setOrders] = useState<OrderItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  const fetchOrders = useCallback(async () => {
    const res = await apiFetch("/orders");
    if (res.code === 0) {
      setOrders(res.data.items || []);
      setTotal(res.data.total || 0);
    }
    setLoading(false);
  }, []);

  useEffect(() => { fetchOrders(); }, [fetchOrders]);

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <h1 className="text-2xl font-bold mb-6">我的订单</h1>
        {[1, 2, 3].map((i) => <Skeleton key={i} className="h-24 mb-4 rounded-lg" />)}
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl">
      <h1 className="text-2xl font-bold mb-6">我的订单</h1>

      {orders.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-lg text-muted-foreground mb-4">暂无订单</p>
          <Link href="/products"><Button>去逛逛</Button></Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => {
            const s = STATUS_MAP[o.status] || { label: o.status, variant: "outline" as const };
            return (
              <Link key={o.id} href={`/orders/${o.id}`}>
                <Card className="hover:shadow-md transition-shadow cursor-pointer">
                  <CardContent className="p-4">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm text-muted-foreground">订单号: {o.order_no}</span>
                      <Badge variant={s.variant}>{s.label}</Badge>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span>{o.item_count} 件商品</span>
                      <div className="flex items-center gap-4">
                        <span className="text-muted-foreground">{o.receiver_name}</span>
                        <span className="text-red-500 font-bold">¥{o.pay_amount.toFixed(2)}</span>
                      </div>
                    </div>
                    <div className="text-xs text-muted-foreground mt-2">
                      {o.created_at?.slice(0, 10)}
                    </div>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
