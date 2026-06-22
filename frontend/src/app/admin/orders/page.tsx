"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiFetch } from "@/lib/api";

const STATUS_LABELS: Record<string, string> = {
  pending_pay: "待付款", paid: "已付款", shipped: "已发货",
  received: "已收货", completed: "已完成", returning: "退货中",
  returned: "已退货", cancelled: "已取消", refunded: "已退款",
};

const FILTERS = ["", "pending_pay", "paid", "shipped", "completed", "returning", "returned", "cancelled", "refunded"];

export default function AdminOrders() {
  const [orders, setOrders] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [carrier, setCarrier] = useState("");
  const [trackingNo, setTrackingNo] = useState("");

  const fetchOrders = useCallback(async () => {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    params.set("page", String(page));
    params.set("page_size", "20");
    const res = await apiFetch("/admin/orders?" + params.toString());
    if (res.code === 0) {
      setOrders(res.data.items || []);
      setTotal(res.data.total || 0);
    }
  }, [status, page]);

  useEffect(() => { fetchOrders(); }, [fetchOrders]);

  async function shipOrder(oid: number) {
    const qs = new URLSearchParams();
    if (carrier) qs.set("carrier", carrier);
    if (trackingNo) qs.set("tracking_no", trackingNo);
    await apiFetch(`/admin/orders/${oid}/ship?${qs.toString()}`, { method: "PUT" });
    setCarrier(""); setTrackingNo("");
    fetchOrders();
  }

  async function refundOrder(oid: number) {
    await apiFetch(`/admin/orders/${oid}/refund`, { method: "PUT" });
    fetchOrders();
  }

  const totalPages = Math.ceil(total / 20);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">订单管理</h1>

      <div className="flex gap-2 mb-4 flex-wrap">
        {FILTERS.map((s) => (
          <Button key={s} variant={status === s ? "default" : "outline"} size="sm"
            onClick={() => { setStatus(s); setPage(1); }}>
            {s || "全部"}
          </Button>
        ))}
      </div>

      <div className="space-y-3">
        {orders.map((o) => (
          <div key={o.id} className="border rounded-lg p-4">
            <div className="flex items-center justify-between mb-2">
              <div className="text-sm">
                <span className="text-muted-foreground">{o.order_no}</span>
                <span className="ml-4">{o.receiver_name}</span>
                <span className="ml-4 font-bold">¥{o.pay_amount}</span>
              </div>
              <Badge>{STATUS_LABELS[o.status] || o.status}</Badge>
            </div>
            <div className="flex gap-2 mt-2">
              {o.status === "paid" && (
                <>
                  <Input placeholder="物流公司" value={carrier}
                    onChange={(e) => setCarrier(e.target.value)} className="w-24 text-xs" />
                  <Input placeholder="运单号" value={trackingNo}
                    onChange={(e) => setTrackingNo(e.target.value)} className="w-28 text-xs" />
                  <Button size="sm" onClick={() => shipOrder(o.id)}>发货</Button>
                </>
              )}
              {(o.status === "paid" || o.status === "shipped") && (
                <Button size="sm" variant="outline" className="text-red-500"
                  onClick={() => refundOrder(o.id)}>退款</Button>
              )}
              {o.status === "returning" && (
                <Button size="sm" variant="default"
                  onClick={async () => {
                    await apiFetch(`/admin/orders/${o.id}/complete-return`, { method: "PUT" });
                    fetchOrders();
                  }}>确认退货</Button>
              )}
            </div>
          </div>
        ))}
      </div>

      {totalPages > 1 && (
        <div className="flex justify-center gap-2 mt-4">
          <Button variant="outline" size="sm" disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}>上一页</Button>
          <span className="text-sm px-4">{page} / {totalPages}</span>
          <Button variant="outline" size="sm" disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}>下一页</Button>
        </div>
      )}
    </div>
  );
}
