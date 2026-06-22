"use client";
import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

interface DocItem {
  id: number; title: string; source_type: string; status: string;
  chunk_count: number; category_id: number | null;
  created_at: string; updated_at: string;
}

export default function AdminKnowledge() {
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [keyword, setKeyword] = useState("");
  const [loading, setLoading] = useState(true);

  // Upload
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState("");

  // Edit
  const [editing, setEditing] = useState<any>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editContent, setEditContent] = useState("");
  const [editOpen, setEditOpen] = useState(false);

  // View detail
  const [viewing, setViewing] = useState<any>(null);
  const [viewOpen, setViewOpen] = useState(false);
  const [reindexing, setReindexing] = useState<number | null>(null);

  const fetchDocs = useCallback(async () => {
    const params = new URLSearchParams();
    if (keyword) params.set("keyword", keyword);
    params.set("page", String(page)); params.set("page_size", "20");
    const res = await apiFetch("/admin/knowledge/documents?" + params.toString());
    if (res.code === 0) {
      setDocs(res.data.items || []);
      setTotal(res.data.total || 0);
    }
    setLoading(false);
  }, [keyword, page]);

  useEffect(() => { fetchDocs(); }, [fetchDocs]);

  async function uploadDoc() {
    if (!file) return;
    setUploading(true); setUploadMsg("");
    const formData = new FormData(); formData.append("file", file);
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    const resp = await fetch(API_BASE + "/admin/knowledge/documents/upload", {
      method: "POST", headers: token ? { Authorization: "Bearer " + token } : {}, body: formData,
    });
    const data = await resp.json();
    setUploading(false);
    if (data.code === 0) {
      setUploadMsg(`"${data.data.title}" 上传成功，点击 Reindex 生成向量`);
      setFile(null); fetchDocs();
    } else {
      setUploadMsg("Error: " + (data.message || "上传失败"));
    }
  }

  async function doReindex(docId: number) {
    setReindexing(docId);
    await apiFetch("/admin/knowledge/documents/" + docId + "/reindex", { method: "POST" });
    setReindexing(null); fetchDocs();
  }

  async function openView(docId: number) {
    const res = await apiFetch("/admin/knowledge/documents/" + docId);
    if (res.code === 0) { setViewing(res.data); setViewOpen(true); }
  }

  async function openEdit(doc: DocItem) {
    const res = await apiFetch("/admin/knowledge/documents/" + doc.id);
    if (res.code === 0) {
      setEditing(res.data);
      setEditTitle(res.data.title);
      setEditContent(res.data.content);
      setEditOpen(true);
    }
  }

  async function saveEdit() {
    if (!editing) return;
    await apiFetch("/admin/knowledge/documents/" + editing.id, {
      method: "PUT", body: JSON.stringify({ title: editTitle, content: editContent }),
    });
    setEditOpen(false); setEditing(null); fetchDocs();
  }

  async function deleteDoc(docId: number) {
    if (!confirm("确定删除？")) return;
    await apiFetch("/admin/knowledge/documents/" + docId, { method: "DELETE" });
    fetchDocs();
  }

  const STATUS_COLOR: Record<string, "default" | "secondary" | "outline"> = {
    published: "default", draft: "secondary", archived: "outline",
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">知识库管理</h1>

      {/* Upload */}
      <Card className="mb-6">
        <CardContent className="p-4">
          <h2 className="font-medium text-sm mb-2">上传文档</h2>
          <div className="flex gap-2 items-center">
            <Input type="file" accept=".txt,.md" onChange={e => setFile(e.target.files?.[0] || null)} className="max-w-xs text-xs" />
            <Button size="sm" onClick={uploadDoc} disabled={!file || uploading}>{uploading ? "上传中..." : "上传"}</Button>
          </div>
          {uploadMsg && <p className="text-xs mt-2 text-green-600">{uploadMsg}</p>}
        </CardContent>
      </Card>

      {/* Search */}
      <div className="flex gap-2 mb-4">
        <Input placeholder="搜索文档标题" value={keyword} onChange={e => setKeyword(e.target.value)}
          onKeyDown={e => { if (e.key === "Enter") { setPage(1); fetchDocs(); } }} className="w-48 text-sm" />
        <Button size="sm" variant="outline" onClick={() => { setPage(1); fetchDocs(); }}>搜索</Button>
      </div>

      {/* Document List */}
      {!loading && docs.length === 0 ? (
        <p className="text-muted-foreground text-sm">暂无文档，上传 .txt/.md 文件开始</p>
      ) : (
        <div className="space-y-2">
          {docs.map(d => (
            <div key={d.id} className="border rounded-lg p-3 flex items-center gap-3">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-sm truncate">{d.title}</span>
                  <Badge variant={STATUS_COLOR[d.status] || "outline"}>{d.status}</Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  {d.source_type} · {d.chunk_count} chunks · {d.updated_at?.slice(0, 10)}
                </p>
              </div>
              <div className="flex gap-1 flex-shrink-0">
                <Button size="sm" variant="ghost" onClick={() => openView(d.id)}>查看</Button>
                <Button size="sm" variant="ghost" onClick={() => openEdit(d)}>编辑</Button>
                <Button size="sm" variant="ghost" onClick={() => doReindex(d.id)}
                  disabled={reindexing === d.id}>
                  {reindexing === d.id ? "索引中..." : "Reindex"}
                </Button>
                <Button size="sm" variant="ghost" className="text-red-500" onClick={() => deleteDoc(d.id)}>删除</Button>
              </div>
            </div>
          ))}
          {total > 20 && (
            <div className="flex justify-center gap-2 pt-2">
              <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>上一页</Button>
              <span className="text-xs px-2">{page}/{Math.ceil(total/20)}</span>
              <Button variant="outline" size="sm" disabled={page >= Math.ceil(total/20)} onClick={() => setPage(p => p + 1)}>下一页</Button>
            </div>
          )}
        </div>
      )}

      {/* View Detail Dialog */}
      <Dialog open={viewOpen} onOpenChange={o => { if (!o) setViewOpen(false); }}>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
          <DialogHeader><DialogTitle>{viewing?.title}</DialogTitle></DialogHeader>
          <div className="mt-4 space-y-3">
            <div className="text-xs text-muted-foreground">
              状态: {viewing?.status} · 分块: {viewing?.chunk_count}
            </div>
            <div className="bg-muted rounded-lg p-3 text-sm whitespace-pre-wrap max-h-64 overflow-y-auto">
              {viewing?.content}
            </div>
            {viewing?.chunks?.length > 0 && (
              <div>
                <h4 className="text-xs font-medium mb-2">分块列表 ({viewing.chunks.length})</h4>
                <div className="space-y-1">
                  {viewing.chunks.map((c: any) => (
                    <div key={c.id} className="text-xs bg-accent rounded p-2">
                      <span className="text-muted-foreground">[{c.index}]</span> {c.content}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={editOpen} onOpenChange={o => { if (!o) setEditOpen(false); }}>
        <DialogContent className="max-w-2xl">
          <DialogHeader><DialogTitle>编辑文档</DialogTitle></DialogHeader>
          <div className="space-y-3 mt-4">
            <div>
              <label className="text-xs font-medium">标题</label>
              <Input value={editTitle} onChange={e => setEditTitle(e.target.value)} className="text-sm" />
            </div>
            <div>
              <label className="text-xs font-medium">内容</label>
              <textarea value={editContent} onChange={e => setEditContent(e.target.value)}
                className="w-full border rounded-md p-3 text-sm min-h-[200px] font-mono" />
            </div>
            <Button onClick={saveEdit} className="w-full">保存</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
