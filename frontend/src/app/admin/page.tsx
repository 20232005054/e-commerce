"use client";

import { useCallback, useEffect, useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";

export default function AdminDashboard() {
  const [stats, setStats] = useState({ products: 0, orders: 0, users: 0 });

  const fetchStats = useCallback(async () => {
    const [p, o] = await Promise.all([
      apiFetch("/products?page_size=1"),
      apiFetch("/admin/orders?page_size=1"),
    ]);
    setStats({
      products: p.data?.total || 0,
      orders: o.data?.total || 0,
      users: 0,
    });
  }, []);

  useEffect(() => { fetchStats(); }, [fetchStats]);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">管理后台</h1>
      <div className="grid grid-cols-3 gap-6">
        <Card>
          <CardContent className="p-6 text-center">
            <p className="text-3xl font-bold">{stats.products}</p>
            <p className="text-sm text-muted-foreground mt-1">商品总数</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 text-center">
            <p className="text-3xl font-bold">{stats.orders}</p>
            <p className="text-sm text-muted-foreground mt-1">订单总数</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 text-center">
            <p className="text-3xl font-bold">--</p>
            <p className="text-sm text-muted-foreground mt-1">用户数</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
