"use client";
import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiFetch } from "@/lib/api";

const SM: Record<string, string> = {pending_pay:"待付款",paid:"已付款",shipped:"已发货",received:"已收货",completed:"已完成",cancelled:"已取消",refunded:"已退款"};
export default function AdminOrders() {
  const [ords,setOrds]=useState<any[]>([]); const [total,setTotal]=useState(0);
  const [status,setStatus]=useState(""); const [page,setPage]=useState(1);
  const [sc,setSc]=useState(""); const [sn,setSn]=useState("");
  const fc=useCallback(async()=>{
    const p=new URLSearchParams();if(status)p.set("status",status);
    p.set("page",String(page));p.set("page_size","20");
    const r=await apiFetch("/admin/orders?"+p.toString());if(r.code===0){setOrds(r.data.items||[]);setTotal(r.data.total||0);}
  },[status,page]);
  useEffect(()=>{fc();},[fc]);
  async function ship(oid:number){const p=new URLSearchParams();if(sc)p.set("carrier",sc);if(sn)p.set("tracking_no",sn);await apiFetch("/admin/orders/"+oid+"/ship?"+p.toString(),{method:"PUT"});fc();}
  async function refund(oid:number){await apiFetch("/admin/orders/"+oid+"/refund",{method:"PUT"});fc();}
  const fb=["","pending_pay","paid","shipped","received","completed","cancelled","refunded"];
  return (<div>
    <h1 className="text-2xl font-bold mb-6">订单管理</h1>
    <div className="flex gap-2 mb-4 flex-wrap">{fb.map(s=><Button key={s} variant={status===s?"default":"outline"} size="sm" onClick={()=>{setStatus(s);setPage(1);}}>{s||"全部"}</Button>)}</div>
    <div className="space-y-3">{ords.map(o=>(<div key={o.id} className="border rounded-lg p-4">
      <div className="flex items-center justify-between mb-2"><div className="text-sm"><span className="text-muted-foreground">{o.order_no}</span><span className="ml-4">{o.receiver_name}</span><span className="ml-4 font-bold">{o.pay_amount}</span></div><Badge>{SM[o.status]||o.status}</Badge></div>
      <div className="flex gap-2 mt-2">{o.status==="paid"&&<><Input placeholder="物流" value={sc} onChange={e=>setSc(e.target.value)} className="w-20 text-xs"/><Input placeholder="单号" value={sn} onChange={e=>setSn(e.target.value)} className="w-28 text-xs"/><Button size="sm" onClick={()=>ship(o.id)}>发货</Button></>}{(o.status==="paid"||o.status==="shipped")&&<Button size="sm" variant="outline" className="text-red-500" onClick={()=>refund(o.id)}>退款</Button>}</div>
    </div>)))}</div>
    {total>20&&(<div className="flex justify-center gap-2 mt-4"><Button variant="outline" size="sm" disabled={page<=1} onClick={()=>setPage(p=>p-1)}>上一页</Button><span className="text-sm px-4">{page}/{Math.ceil(total/20)}</span><Button variant="outline" size="sm" disabled={page>=Math.ceil(total/20)} onClick={()=>setPage(p=>p+1)}>下一页</Button></div>)}
  </div>);
}
