"use client";
import { useCallback, useEffect, useState } from "react";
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

function emptyForm() {
  return {
    title: "", subtitle: "", spu_code: "", category_id: "", brand_id: "",
    main_image: "", description: "", detail_html: "",
    is_new: false, is_recommended: false,
    skus: [{ spec_desc: "", price: 0, stock: 100 }],
    images: [] as any[], attrs: [] as any[],
  };
}

export default function AdminProducts() {
  const [products, setProducts] = useState<any[]>([]); const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1); const [keyword, setKw] = useState("");
  const [form, setForm] = useState<any>(emptyForm());
  const [editing, setEditing] = useState<any>(null); const [showForm, setShowForm] = useState(false);
  const [cats, setCats] = useState<CatOption[]>([]);
  const [brands, setBrands] = useState<BrandOption[]>([]);
  const [uploading, setUploading] = useState<string | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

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
    setForm(emptyForm()); setEditing(null); setShowForm(false);
  }

  async function editProduct(p: any) {
    setLoadingDetail(true);
    setEditing(p); setShowForm(true);

    // 从详情 API 获取完整数据
    const res = await apiFetch(`/products/${p.id}`);
    if (res.code === 0) {
      const d = res.data;
      setForm({
        title: d.title || "",
        subtitle: d.subtitle || "",
        spu_code: d.spu_code || "",
        category_id: d.category_id ? String(d.category_id) : "",
        brand_id: d.brand_id ? String(d.brand_id) : "",
        main_image: d.main_image || "",
        description: d.description || "",
        detail_html: d.detail_html || "",
        is_new: d.is_new || false,
        is_recommended: d.is_recommended || false,
        skus: d.skus?.length ? d.skus.map((s: any) => ({
          spec_desc: s.spec_desc || "",
          price: s.price,
          stock: s.stock,
        })) : [{ spec_desc: "", price: d.min_price, stock: 100 }],
        images: d.images?.length ? d.images.map((img: any) => ({
          image_url: img.image_url,
          sort_order: img.sort_order || 0,
        })) : [],
        attrs: d.attrs?.length ? d.attrs.map((a: any) => ({
          attr_name: a.attr_name,
          attr_value: a.attr_value,
          sort_order: a.sort_order || 0,
        })) : [],
      });
    }
    setLoadingDetail(false);
  }

  async function saveProduct() {
    const body: any = {
      title: form.title,
      subtitle: form.subtitle || null,
      spu_code: form.spu_code || null,
      category_id: Number(form.category_id) || null,
      brand_id: Number(form.brand_id) || null,
      main_image: form.main_image || null,
      description: form.description || null,
      detail_html: form.detail_html || null,
      is_new: form.is_new,
      is_recommended: form.is_recommended,
      images: (form.images || []).filter((img: any) => img.image_url),
      skus: form.skus.filter((s: any) => s.price > 0).map((s: any) => ({
        spec_desc: s.spec_desc || "default", price: Number(s.price), stock: Number(s.stock) || 100,
      })),
      attrs: (form.attrs || []).filter((a: any) => a.attr_name),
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
      const idx = Number(target.replace("img-", ""));
      const images = [...(form.images || [])];
      images[idx] = { ...images[idx], image_url: url };
      setForm({ ...form, images });
    }
    setUploading(null);
  }

  function addImage() { setForm({ ...form, images: [...(form.images || []), { image_url: "", sort_order: 0 }] }); }
  function removeImage(i: number) { const images = [...form.images]; images.splice(i, 1); setForm({ ...form, images }); }
  function updateImage(i: number, val: any) { const images = [...form.images]; images[i] = { ...images[i], ...val }; setForm({ ...form, images }); }

  function addAttr() { setForm({ ...form, attrs: [...(form.attrs || []), { attr_name: "", attr_value: "", sort_order: 0 }] }); }
  function removeAttr(i: number) { const attrs = [...form.attrs]; attrs.splice(i, 1); setForm({ ...form, attrs }); }
  function updateAttr(i: number, field: string, val: string) { const attrs = [...form.attrs]; attrs[i] = { ...attrs[i], [field]: val }; setForm({ ...form, attrs }); }

  async function del(id: number) { await apiFetch("/admin/products/" + id, { method: "DELETE" }); fc(); }
  async function toggle(pid: number) { await apiFetch("/admin/products/" + pid + "/on-sale", { method: "PUT" }); fc(); }

  function addSku() { setForm({ ...form, skus: [...form.skus, { spec_desc: "", price: 0, stock: 100 }] }); }
  function updateSku(i: number, field: string, val: any) { const skus = [...form.skus]; skus[i] = { ...skus[i], [field]: val }; setForm({ ...form, skus }); }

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
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-medium">{editing ? `编辑: ${editing.title}` : "创建商品"}</h2>
            {loadingDetail && <span className="text-xs text-muted-foreground">加载详情中...</span>}
          </div>

          {!loadingDetail && (
            <>
              {/* Basic Info */}
              <div className="grid grid-cols-2 gap-3 text-sm mb-4">
                <div><label className="text-xs">标题*</label><Input value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} /></div>
                <div><label className="text-xs">副标题</label><Input value={form.subtitle || ""} onChange={e => setForm({ ...form, subtitle: e.target.value })} /></div>
                <div><label className="text-xs">SPU编码</label><Input value={form.spu_code || ""} onChange={e => setForm({ ...form, spu_code: e.target.value })} /></div>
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
                <div className="flex items-end gap-4 pb-1">
                  <label className="flex items-center gap-1 text-xs cursor-pointer">
                    <input type="checkbox" checked={form.is_new} onChange={e => setForm({ ...form, is_new: e.target.checked })} className="w-4 h-4" />
                    新品
                  </label>
                  <label className="flex items-center gap-1 text-xs cursor-pointer">
                    <input type="checkbox" checked={form.is_recommended} onChange={e => setForm({ ...form, is_recommended: e.target.checked })} className="w-4 h-4" />
                    推荐
                  </label>
                </div>
              </div>

              {/* Main Image */}
              <div className="mb-4">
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

              {/* Images (轮播图) */}
              <div className="mb-4">
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs">商品轮播图</label>
                  <Button variant="ghost" size="sm" className="text-xs" onClick={addImage}>+ 添加</Button>
                </div>
                {(form.images || []).map((img: any, i: number) => (
                  <div key={i} className="flex gap-2 mb-2 items-center">
                    <Input value={img.image_url || ""} onChange={e => updateImage(i, { image_url: e.target.value })}
                      placeholder={`图 ${i + 1} URL 或上传`} className="flex-1 text-xs" />
                    <input type="file" accept="image/*" className="hidden" id={`img-upload-${i}`}
                      onChange={async e => { const f = e.target.files?.[0]; if (f) await handleUpload(`img-${i}`, f); }} />
                    <Button variant="outline" size="sm" disabled={uploading === `img-${i}`}
                      onClick={() => document.getElementById(`img-upload-${i}`)?.click()}>
                      {uploading === `img-${i}` ? "..." : "上传"}
                    </Button>
                    {img.image_url && <img src={imgUrl(img.image_url)} alt="" className="w-10 h-10 object-cover rounded" />}
                    <Button variant="ghost" size="sm" className="text-red-500" onClick={() => removeImage(i)}>✕</Button>
                  </div>
                ))}
              </div>

              {/* Description + Detail HTML */}
              <div className="grid grid-cols-2 gap-3 mb-4">
                <div><label className="text-xs">简介描述</label><Input value={form.description || ""} onChange={e => setForm({ ...form, description: e.target.value })} /></div>
                <div><label className="text-xs">详情HTML</label><Input value={form.detail_html || ""} onChange={e => setForm({ ...form, detail_html: e.target.value })} placeholder="<p>...</p>" /></div>
              </div>

              {/* SKU 列表 */}
              <div className="mb-4">
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs font-medium">SKU 列表</label>
                  <Button variant="ghost" size="sm" className="text-xs" onClick={addSku}>+ 添加</Button>
                </div>
                {form.skus.map((s: any, i: number) => (
                  <div key={i} className="flex gap-2 mb-2 items-end">
                    <div>
                      <label className="text-xs text-muted-foreground mb-0.5 block">规格名称</label>
                      <Input value={s.spec_desc} onChange={e => updateSku(i, "spec_desc", e.target.value)} className="w-32 text-xs" />
                    </div>
                    <div>
                      <label className="text-xs text-muted-foreground mb-0.5 block">价格</label>
                      <Input type="number" value={s.price} onChange={e => updateSku(i, "price", e.target.value)} className="w-24 text-xs" />
                    </div>
                    <div>
                      <label className="text-xs text-muted-foreground mb-0.5 block">库存</label>
                      <Input type="number" value={s.stock} onChange={e => updateSku(i, "stock", e.target.value)} className="w-20 text-xs" />
                    </div>
                    {form.skus.length > 1 && (
                      <Button variant="ghost" size="sm" className="text-red-500"
                        onClick={() => { const skus = [...form.skus]; skus.splice(i, 1); setForm({ ...form, skus }); }}>
                        ✕
                      </Button>
                    )}
                  </div>
                ))}
              </div>

              {/* Attrs (规格参数) */}
              <div className="mb-4">
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs font-medium">规格参数（属性名/属性值）</label>
                  <Button variant="ghost" size="sm" className="text-xs" onClick={addAttr}>+ 添加</Button>
                </div>
                {(form.attrs || []).map((a: any, i: number) => (
                  <div key={i} className="flex gap-2 mb-2">
                    <Input placeholder="属性名" value={a.attr_name} onChange={e => updateAttr(i, "attr_name", e.target.value)} className="w-32 text-xs" />
                    <Input placeholder="属性值" value={a.attr_value} onChange={e => updateAttr(i, "attr_value", e.target.value)} className="flex-1 text-xs" />
                    <Button variant="ghost" size="sm" className="text-red-500" onClick={() => removeAttr(i)}>✕</Button>
                  </div>
                ))}
              </div>

              <div className="flex gap-2">
                <Button onClick={saveProduct}>{editing ? "更新" : "创建"}</Button>
                <Button variant="outline" onClick={resetForm}>取消</Button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Product List */}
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
