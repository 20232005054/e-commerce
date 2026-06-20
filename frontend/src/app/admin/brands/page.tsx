"use client";
import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";
export default function AdminBrands() {
  const [items,setItems]=useState<any[]>([]); const [name,setName]=useState(""); const [desc,setDesc]=useState(""); const [editing,setEditing]=useState<any>(null);
  const fc=useCallback(async()=>{const r=await apiFetch("/brands");if(r.code===0)setItems(r.data||[]);},[]);
  useEffect(()=>{fc();},[fc]);
  async function save(){
    if(!name)return;
    const body={name,description:desc||null};
    if(editing){await apiFetch("/admin/brands/"+editing.id,{method:"PUT",body:JSON.stringify(body)});}
    else {await apiFetch("/admin/brands",{method:"POST",body:JSON.stringify(body)});}
    setName("");setDesc("");setEditing(null);fc();
  }
  async function del(id:number){await apiFetch("/admin/brands/"+id,{method:"DELETE"});fc();}
  function edit(b:any){setEditing(b);setName(b.name);setDesc(b.description||"");}
  return (<div>
    <h1 className="text-2xl font-bold mb-6">品牌管理</h1>
    <div className="flex gap-2 mb-6"><Input placeholder="品牌名" value={name} onChange={e=>setName(e.target.value)} className="w-48"/><Input placeholder="描述" value={desc} onChange={e=>setDesc(e.target.value)} className="w-64"/><Button onClick={save}>{editing?"更新":"创建"}</Button>{editing&&<Button variant="outline" onClick={()=>{setEditing(null);setName("");setDesc("");}}>取消</Button>}</div>
    <div className="space-y-1">{items.map(b=><div key={b.id} className="flex items-center gap-2 p-2 border rounded text-sm"><span className="font-medium">{b.name}</span><span className="text-muted-foreground text-xs ml-2">{b.description}</span><div className="ml-auto flex gap-1"><Button variant="ghost" size="sm" onClick={()=>edit(b)}>编辑</Button><Button variant="ghost" size="sm" className="text-red-500" onClick={()=>del(b.id)}>删除</Button></div></div>)}</div>
  </div>);
}