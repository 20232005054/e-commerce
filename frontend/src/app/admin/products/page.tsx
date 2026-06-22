"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";

function imgUrl(p: string | null): string {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

interface CatOption { id: number; name: string; level: number; parent_id: number | null; }
interface BrandOption { id: number; name: string; }

async function uploadImage(file: File): Promise<string> {
  const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
  const fd = new FormData(); fd.append("file", file);
  const resp = await fetch(API_BASE + "/admin/upload/image", {
    method: "POST", headers: token ? { Authorization: "Bearer " + token } : {}, body: fd,
  });
  const d = await resp.json();
  if (d.code === 0) return d.data.url;
  throw new Error(d.message || "Upload failed");
}

export default function AdminProducts() {
  const [products, setProducts] = useState<any[]>([]); const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1); const [keyword, setKw] = useState("");
  const [form, setForm] = useState<any>({ title: "", subtitle: "", category_id: "", brand_id: "", main_image: "", description: "", is_new: false, skus: [{ spec_desc: "", price: 0, stock: 100 }], images: [], attrs: [] });
  const [editing, setEditing] = useState<any>(null); const [showForm, setShowForm] = useState(false);
  const [cats, setCats] = useState<CatOption[]>([]);
  const [brands, setBrands] = useState<BrandOption[]>([]);
  const [uploading, setUploading] = useState<string | null>(null); // "main" or "img-0"

  function flatTree(arr: any[], level = 0): CatOption[] {
    return arr.flatMap((c: any) => [
      { id: c.id, name: c.name, level: c.level, parent_id: c.parent_id },
      ...flatTree(c.children || [], level + 1),
    ]);
  }

  const fc = useCallback(async () => {
    const p = new URLSearchParams();
    if (keyword) p.set("keyword", keyword);
    p.set("page", String(page)); p.set("page_size", "10");
    const r = await apiFetch("/products?" + p.toString());
    if (r.code === 0) { setProducts(r.data.items || []); setTotal(r.data.total || 0); }
  }, [keyword, page]);
  useEffect(() => { fc(); }, [fc]);

  useEffect(() => {
    apiFetch("/categories").then(r => { if (r.code === 0) setCats(flatTree(r.data || [])); });
    apiFetch("/brands").then(r => { if (r.code === 0) setBrands(r.data || []); });
  }, []);

  function resetForm() {
    setForm({ title: "", subtitle: "", category_id: "", brand_id: "", main_image: "", description: "", is_new: false, skus: [{ spec_desc: "", price: 0, stock: 100 }], images: [], attrs: [] });
    setEditing(null); setShowForm(false);
  }
  function editProduct(p: any) {
    setForm({
      title: p.title || "", subtitle: p.subtitle || "",
      category_id: p.category_id ? String(p.category_id) : "",
      brand_id: p.brand_id ? String(p.brand_id) : "",
      main_image: p.main_image || "", description: p.description || "",
      is_new: p.is_new || false, skus: [{ spec_desc: "", price: p.min_price, stock: 100 }],
      images: [], attrs: [],
    });
    setEditing(p); setShowForm(true);
  }

  async function saveProduct() {
    const body: any = {
      title: form.title, subtitle: form.subtitle || null,
      category_id: Number(form.category_id) || null,
      brand_id: Number(form.brand_id) || null,
      main_image: form.main_image || null,
      description: form.description || null, is_new: form.is_new,
      images: (form.images || []).filter((img: any) => img.image_url),
      skus: form.skus.filter((s: any) => s.price > 0).map((s: any) => ({ spec_desc: s.spec_desc || "default", price: Number(s.price), stock: Number(s.stock) || 100 })),
      attrs: form.attrs || [],
    };
    const url = editing ? "/admin/products/" + editing.id : "/admin/products";
    await apiFetch(url, { method: editing ? "PUT" : "POST", body: JSON.stringify(body) });
    resetForm(); fc();
  }

  async function handleUpload(target: "main" | string, file: File) {
    setUploading(target);
    const url = await uploadImage(file);
    if (target === "main") {
      setForm({ ...form, main_image: url });
    } else {
      // target is "img-{index}"
      const idx = Number(target.replace("img-", ""));
      const images = [...(form.images || [])];
      images[idx] = { ...images[idx], image_url: url };
      setForm({ ...form, images });
    }
    setUploading(null);
  }

  function addImage() { setForm({ ...form, images: [...(form.images || []), { image_url: "", sort_order: 0 }] }); }
  function removeImage(i: number) {
    const images = [...form.images]; images.splice(i, 1); setForm({ ...form, images });
  }
  function updateImage(i: number, val: any) {
    const images = [...form.images]; images[i] = { ...images[i], ...val }; setForm({ ...form, images });
  }

  async function del(id: number) { await apiFetch("/admin/products/" + id, { method: "DELETE" }); fc(); }
  async function toggle(pid: number) { await apiFetch("/admin/products/" + pid + "/on-sale", { method: "PUT" }); fc(); }

  function addSku() { setForm({ ...form, skus: [...form.skus, { spec_desc: "", price: 0, stock: 100 }] }); }
  function updateSku(i: number, field: string, val: any) {
    const skus = [...form.skus]; skus[i] = { ...skus[i], [field]: val }; setForm({ ...form, skus });
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">商品管理</h1>
      <div className="flex gap-2 mb-4">
        <Input placeholder="搜索" value={keyword} onChange={e => setKw(e.target.value)} onKeyDown={e => { if (e.key === "Enter") { setPage(1); fc(); } }} className="w-48" />
        <Button onClick={() => { setPage(1); fc(); }}>搜索</Button>
        <Button onClick={() => { resetForm(); setShowForm(true); }} className="ml-auto">+ 创建商品</Button>
      </div>

      {showForm && (
        <div className="border rounded-lg p-4 mb-6 bg-muted/10">
          <h2 className="font-medium mb-3">{editing ? "编辑商品" : "创建商品"}</h2>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div><label className="text-xs">标题*</label><Input value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} /></div>
            <div><label className="text-xs">副标题</label><Input value={form.subtitle || ""} onChange={e => setForm({ ...form, subtitle: e.target.value })} /></div>
            <div>
              <label className="text-xs mb-1 block">分类*</label>
              <Select value={form.category_id || "none"} onValueChange={v => setForm({ ...form, category_id: v === "none" ? "" : v })}>
                <SelectTrigger className="h-9 text-xs"><SelectValue placeholder="选择分类" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">请选择</SelectItem>
                  {cats.map(c => (
                    <SelectItem key={c.id} value={String(c.id)}>
                      {"  ".repeat(c.level)} {c.name} {c.level === 1 ? "(一级)" : c.level === 2 ? "(二级)" : "(三级)"}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-xs mb-1 block">品牌</label>
              <Select value={form.brand_id || "none"} onValueChange={v => setForm({ ...form, brand_id: v === "none" ? "" : v })}>
                <SelectTrigger className="h-9 text-xs"><SelectValue placeholder="选择品牌" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">无品牌</SelectItem>
                  {brands.map(b => <SelectItem key={b.id} value={String(b.id)}>{b.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>

            {/* 主图：URL + 上传 */}
            <div className="col-span-2">
              <label className="text-xs mb-1 block">主图</label>
              <div className="flex gap-2">
                <Input value={form.main_image || ""} onChange={e => setForm({ ...form, main_image: e.target.value })}
                  placeholder="图片 URL 或上传" className="flex-1 text-xs" />
                <input type="file" accept="image/*" className="hidden" id="main-img-upload"
                  onChange={async e => { const f = e.target.files?.[0]; if (f) await handleUpload("main", f); }} />
                <Button variant="outline" size="sm" disabled={uploading === "main"}
                  onClick={() => document.getElementById("main-img-upload")?.click()}>
                  {uploading === "main" ? "..." : "上传"}
                </Button>
              </div>
              {form.main_image && (
                <img src={imgUrl(form.main_image)} alt="" className="mt-2 w-20 h-20 object-cover rounded border" />
              )}
            </div>

            {/* 轮播图 */}
            <div className="col-span-2">
              <div className="flex items-center justify-between mb-2">
                <label className="text-xs">商品轮播图</label>
                <Button variant="ghost" size="sm" className="text-xs" onClick={addImage}>+ 添加图片</Button>
              </div>
              {(form.images || []).map((img: any, i: number) => (
                <div key={i} className="flex gap-2 mb-2 items-center">
                  <Input value={img.image_url || ""} onChange={e => updateImage(i, { image_url: e.target.value })}
                    placeholder={`图片 ${i + 1} URL 或上传`} className="flex-1 text-xs" />
                  <input type="file" accept="image/*" className="hidden" id={`img-upload-${i}`}
                    onChange={async e => { const f = e.target.files?.[0]; if (f) await handleUpload(`img-${i}`, f); }} />
                  <Button variant="outline" size="sm" disabled={uploading === `img-${i}`}
                    onClick={() => document.getElementById(`img-upload-${i}`)?.click()}>
                    {uploading === `img-${i}` ? "..." : "上传"}
                  </Button>
                  {img.image_url && (
                    <img src={imgUrl(img.image_url)} alt="" className="w-10 h-10 object-cover rounded" />
                  )}
                  <Button variant="ghost" size="sm" className="text-red-500" onClick={() => removeImage(i)}>✕</Button>
                </div>
              ))}
            </div>

            <div className="col-span-2"><label className="text-xs">描述</label><Input value={form.description || ""} onChange={e => setForm({ ...form, description: e.target.value })} /></div>
          </div>

          <h3 className="text-sm font-medium mt-4 mb-2">SKU 列表</h3>
          {form.skus.map((s: any, i: number) => (
            <div key={i} className="flex gap-2 mb-2">
              <Input placeholder="规格" value={s.spec_desc} onChange={e => updateSku(i, "spec_desc", e.target.value)} className="w-32 text-xs" />
              <Input placeholder="价格" type="number" value={s.price} onChange={e => updateSku(i, "price", e.target.value)} className="w-24 text-xs" />
              <Input placeholder="库存" type="number" value={s.stock} onChange={e => updateSku(i, "stock", e.target.value)} className="w-20 text-xs" />
            </div>
          ))}
          <Button variant="outline" size="sm" onClick={addSku}>+ 添加SKU</Button>

          <div className="flex gap-2 mt-4">
            <Button onClick={saveProduct}>{editing ? "更新" : "创建"}</Button>
            <Button variant="outline" onClick={resetForm}>取消</Button>
          </div>
        </div>
      )}

      <div className="space-y-2">
        {products.map(p => (
          <div key={p.id} className="flex items-center gap-4 p-3 border rounded-lg text-sm">
            <div className="w-12 h-12 bg-accent rounded flex-shrink-0 overflow-hidden">
              {p.main_image ? <img src={imgUrl(p.main_image)} alt="" className="w-full h-full object-cover" /> : <div className="w-full h-full flex items-center justify-center text-xs text-muted-foreground">无图</div>}
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-medium truncate">{p.title}</p>
              <p className="text-xs text-muted-foreground">{p.category_name} | {p.min_price}-{p.max_price} | 售{p.sales_count} | {p.is_on_sale ? "上架" : "下架"}</p>
            </div>
            <div className="flex gap-1 flex-shrink-0">
              <Button variant="ghost" size="sm" onClick={() => editProduct(p)}>编辑</Button>
              <Button variant="ghost" size="sm" onClick={() => toggle(p.id)}>{p.is_on_sale ? "下架" : "上架"}</Button>
              <Button variant="ghost" size="sm" className="text-red-500" onClick={() => del(p.id)}>删除</Button>
            </div>
          </div>
        ))}
      </div>
      {total > 10 && (
        <div className="flex justify-center gap-2 mt-4">
          <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>上一页</Button>
          <span className="text-sm px-4">{page}/{Math.ceil(total / 10)}</span>
          <Button variant="outline" size="sm" disabled={page >= Math.ceil(total / 10)} onClick={() => setPage(p => p + 1)}>下一页</Button>
        </div>
      )}
    </div>
  );
}
