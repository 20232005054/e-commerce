"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { apiFetch } from "@/lib/api";

interface OrderDetail {
  id: number;
  order_no: string;
  status: string;
  receiver_name: string;
  receiver_phone: string;
  receiver_address: string;
  total_amount: number;
  discount_amount: number;
  freight_amount: number;
  pay_amount: number;
  user_remark: string | null;
  created_at: string;
  paid_at: string | null;
  items: { product_id: number; sku_id: number; product_title: string; product_image: string | null; sku_spec: string | null; unit_price: number; quantity: number; total_price: number }[];
  payment: { pay_no: string | null; pay_method: string; status: string; paid_at: string | null } | null;
  status_logs: { from_status: string | null; to_status: string; remark: string | null; created_at: string }[];
}

const STATUS_MAP: Record<string, { label: string; variant: "default" | "secondary" | "outline" | "destructive"; color: string }> = {
  pending_pay: { label: "待付款", variant: "secondary", color: "text-orange-500" },
  paid: { label: "已付款", variant: "default", color: "text-blue-500" },
  shipped: { label: "已发货", variant: "default", color: "text-blue-500" },
  received: { label: "已收货", variant: "outline", color: "text-green-500" },
  completed: { label: "已完成", variant: "outline", color: "text-green-500" },
  returning: { label: "退货中", variant: "secondary", color: "text-orange-500" },
  returned: { label: "已退货", variant: "outline", color: "text-gray-500" },
  cancelled: { label: "已取消", variant: "destructive", color: "text-gray-500" },
  refunded: { label: "已退款", variant: "destructive", color: "text-gray-500" },
};

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [order, setOrder] = useState<OrderDetail | null>(null);
  const [paying, setPaying] = useState(false);
  const [cancelling, setCancelling] = useState(false);

  const fetchOrder = useCallback(async () => {
    const res = await apiFetch(`/orders/${id}`);
    if (res.code !== 0) {
      setError(res.message || "订单不存在");
      setLoading(false);
      return;
    }
    setOrder(res.data);
    setLoading(false);
  }, [id]);

  useEffect(() => { fetchOrder(); }, [fetchOrder]);

  async function handlePay() {
    if (!order) return;
    setPaying(true);
    const res = await apiFetch(`/orders/${order.id}/pay`, {
      method: "POST",
      body: JSON.stringify({ pay_method: "mock" }),
    });
    setPaying(false);
    if (res.code === 0) {
      await fetchOrder();
    } else {
      alert(res.message);
    }
  }

  async function handleCancel() {
    if (!order) return;
    if (!confirm("确定取消订单？")) return;
    setCancelling(true);
    const res = await apiFetch(`/orders/${order.id}/cancel`, { method: "PUT" });
    setCancelling(false);
    if (res.code === 0) {
      await fetchOrder();
    } else {
      alert(res.message);
    }
  }

  async function handleReceive() {
    if (!order) return;
    const res = await apiFetch(`/orders/${order.id}/receive`, { method: "PUT" });
    if (res.code === 0) {
      await fetchOrder();
    } else {
      alert(res.message);
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <Skeleton className="h-8 w-48 mb-6" />
        <Skeleton className="h-40 mb-4" />
        <Skeleton className="h-60" />
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl text-center">
        <p className="text-lg text-muted-foreground mb-4">{error || "订单不存在"}</p>
        <Link href="/orders"><Button variant="outline">返回订单列表</Button></Link>
      </div>
    );
  }

  const s = STATUS_MAP[order.status] || { label: order.status, variant: "outline" as const, color: "" };

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl">
      {/* Breadcrumb */}
      <div className="text-sm text-muted-foreground mb-4">
        <Link href="/orders" className="hover:text-primary">我的订单</Link>
        <span className="mx-2">/</span>
        <span className="text-foreground">订单详情</span>
      </div>

      {/* Status Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">订单详情</h1>
          <p className="text-sm text-muted-foreground mt-1">订单号: {order.order_no}</p>
        </div>
        <div className="text-right">
          <Badge variant={s.variant} className="text-base px-4 py-1">{s.label}</Badge>
        </div>
      </div>

      {/* Status Timeline */}
      <Card className="mb-6">
        <CardContent className="p-4">
          <div className="flex items-center gap-2 text-sm overflow-x-auto">
            {[
              { key: "created", label: "已下单", done: true },
              { key: "paid", label: "已付款", done: ["paid", "shipped", "received", "completed"].includes(order.status) },
              { key: "shipped", label: "已发货", done: ["shipped", "received", "completed"].includes(order.status) },
              { key: "received", label: "已收货", done: ["received", "completed"].includes(order.status) },
              { key: "completed", label: "已完成", done: order.status === "completed" },
            ].filter(s => {
              if (order.status === "cancelled") return s.key === "created";
              if (order.status === "refunded") return ["created", "paid"].includes(s.key);
              return true;
            }).map((step, i, arr) => (
              <div key={step.key} className="flex items-center gap-2 flex-shrink-0">
                <div className={`flex flex-col items-center`}>
                  <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs ${
                    step.done ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"
                  }`}>
                    {step.done ? "✓" : i + 1}
                  </div>
                  <span className={`text-xs mt-1 whitespace-nowrap ${step.done ? "text-primary" : "text-muted-foreground"}`}>
                    {step.label}
                  </span>
                </div>
                {i < arr.length - 1 && (
                  <div className={`w-8 h-0.5 mt-[-1rem] ${step.done ? "bg-primary" : "bg-muted"}`} />
                )}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Address */}
      <Card className="mb-6">
        <CardContent className="p-4">
          <h3 className="text-sm font-medium mb-2">收货信息</h3>
          <p className="text-sm">
            {order.receiver_name} {order.receiver_phone}
          </p>
          <p className="text-sm text-muted-foreground mt-1">{order.receiver_address}</p>
        </CardContent>
      </Card>

      {/* Items */}
      <Card className="mb-6">
        <CardContent className="p-4">
          <h3 className="text-sm font-medium mb-3">商品明细</h3>
          <div className="space-y-3">
            {order.items.map((item, i) => (
              <div key={i} className="flex items-center justify-between text-sm">
                <div className="flex-1 min-w-0">
                  <p className="font-medium truncate">{item.product_title}</p>
                  {item.sku_spec && <p className="text-xs text-muted-foreground">{item.sku_spec}</p>}
                </div>
                <div className="text-right flex-shrink-0 ml-4">
                  <p>¥{item.unit_price} × {item.quantity}</p>
                  <p className="font-medium">¥{item.total_price}</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Amount */}
      <Card className="mb-6">
        <CardContent className="p-4 space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">商品总额</span>
            <span>¥{order.total_amount.toFixed(2)}</span>
          </div>
          {order.discount_amount > 0 && (
            <div className="flex justify-between text-red-500">
              <span>优惠</span>
              <span>-¥{order.discount_amount.toFixed(2)}</span>
            </div>
          )}
          <div className="flex justify-between">
            <span className="text-muted-foreground">运费</span>
            <span>¥{order.freight_amount.toFixed(2)}</span>
          </div>
          <Separator />
          <div className="flex justify-between font-bold text-base">
            <span>实付金额</span>
            <span className="text-red-500">¥{order.pay_amount.toFixed(2)}</span>
          </div>
          {order.user_remark && (
            <p className="text-xs text-muted-foreground mt-2">
              备注: {order.user_remark}
            </p>
          )}
        </CardContent>
      </Card>

      {/* Payment Info */}
      {order.payment && (
        <Card className="mb-6">
          <CardContent className="p-4 text-sm">
            <h3 className="font-medium mb-2">支付信息</h3>
            <p>支付方式: {order.payment.pay_method === "mock" ? "模拟支付" : order.payment.pay_method}</p>
            <p>支付状态: {order.payment.status}</p>
            {order.payment.paid_at && <p>支付时间: {order.payment.paid_at.slice(0, 19)}</p>}
          </CardContent>
        </Card>
      )}

      {/* Actions */}
      <div className="flex gap-4">
        {order.status === "pending_pay" && (
          <>
            <Button size="lg" className="flex-1" onClick={handlePay} disabled={paying}>
              {paying ? "支付中..." : "去支付"}
            </Button>
            <Button size="lg" variant="outline" className="flex-1" onClick={handleCancel} disabled={cancelling}>
              {cancelling ? "取消中..." : "取消订单"}
            </Button>
          </>
        )}
        {order.status === "shipped" && (
          <Button size="lg" className="flex-1" onClick={handleReceive}>
            确认收货
          </Button>
        )}
        {order.status === "completed" && (
          <>
            <Button size="lg" variant="outline" className="flex-1 text-orange-500" onClick={async () => {
              if (!confirm("确定申请退货？")) return;
              const res = await apiFetch(`/orders/${order.id}/return`, { method: "PUT" });
              if (res.code === 0) fetchOrder();
              else alert(res.message);
            }}>
              申请退货
            </Button>
            {order.items.map((item, i) => (
              <Link key={i} href={`/products/${item.product_id}?review=1&order_id=${order.id}&sku_id=${item.sku_id}`} className="flex-1">
                <Button variant="default" className="w-full" size="lg">
                  评价 {item.product_title.slice(0, 8)}...
                </Button>
              </Link>
            ))}
            <Link href={`/chat?order_id=${order.id}`} className="flex-1">
              <Button variant="outline" className="w-full">联系客服</Button>
            </Link>
          </>
        )}
        {["paid", "shipped"].includes(order.status) && (
          <Link href={`/chat?order_id=${order.id}`} className="flex-1">
            <Button variant="outline" className="w-full">联系客服</Button>
          </Link>
        )}
        {order.status === "returning" && (
          <p className="text-sm text-orange-500">退货处理中，请耐心等待</p>
        )}
      </div>

      {/* Status Logs */}
      {order.status_logs.length > 0 && (
        <Card className="mt-6">
          <CardContent className="p-4">
            <h3 className="text-sm font-medium mb-3">订单跟踪</h3>
            <div className="space-y-2">
              {order.status_logs.map((log, i) => (
                <div key={i} className="flex items-center gap-3 text-sm text-muted-foreground">
                  <div className="w-2 h-2 rounded-full bg-primary" />
                  <span>
                    {log.to_status === "pending_pay" && "订单创建"}
                    {log.to_status === "paid" && "支付成功"}
                    {log.to_status === "shipped" && "已发货"}
                    {log.to_status === "received" && "已收货"}
                    {log.to_status === "cancelled" && "订单取消"}
                    {log.to_status === "refunded" && "已退款"}
                  </span>
                  <span className="text-xs">{log.created_at?.slice(0, 19)}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
