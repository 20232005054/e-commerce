"use client";
import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";
export default function AdminCategories() {
  const [cats, setCats] = useState<any[]>([]); const [name,setName]=useState(""); const [slug,setSlug]=useState("");
  const [parentId,setParentId]=useState(0); const [editing,setEditing]=useState<any>(null);
  const fc=useCallback(async()=>{const r=await apiFetch("/categories");if(r.code===0)setCats(flat(r.data));},[]);
  useEffect(()=>{fc();},[fc]);
  function flat(arr:any[],level=0):any[]{return arr.flatMap(c=>[{...c,level},...flat(c.children||[],level+1)]);}
  async function save(){
    const body={name,slug,parent_id:parentId||null};
    if(editing){await apiFetch("/admin/categories/"+editing.id,{method:"PUT",body:JSON.stringify(body)});}
    else {await apiFetch("/admin/categories",{method:"POST",body:JSON.stringify(body)});}
    setName("");setSlug("");setEditing(null);fc();
  }
  async function del(id:number){await apiFetch("/admin/categories/"+id,{method:"DELETE"});fc();}
  function edit(c:any){setEditing(c);setName(c.name);setSlug(c.slug);setParentId(c.parent_id||0);}
  return (<div>
    <h1 className="text-2xl font-bold mb-6">分类管理</h1>
    <div className="flex gap-2 mb-6">{["名称","slug"].map((p,i)=><Input key={i} placeholder={p} value={i===0?name:slug} onChange={e=>i===0?setName(e.target.value):setSlug(e.target.value)} className="w-40"/>)}
      <Input placeholder="父分类ID(可空)" value={parentId||""} onChange={e=>setParentId(Number(e.target.value)||0)} className="w-32"/>
      <Button onClick={save}>{editing?"更新":"创建"}</Button>
      {editing&&<Button variant="outline" onClick={()=>{setEditing(null);setName("");setSlug("");setParentId(0);}}>取消</Button>}
    </div>
    <div className="space-y-1">{cats.map(c=><div key={c.id} className="flex items-center gap-2 p-2 border rounded text-sm">
      <span style={{paddingLeft:c.level*16}}>{c.level>0?"└":""}{c.name} <span className="text-muted-foreground text-xs">({c.slug})</span></span>
      <div className="ml-auto flex gap-1"><Button variant="ghost" size="sm" onClick={()=>edit(c)}>编辑</Button><Button variant="ghost" size="sm" className="text-red-500" onClick={()=>del(c.id)}>删除</Button></div>
    </div>)}</div>
  </div>);
}