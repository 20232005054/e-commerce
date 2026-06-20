"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

export default function AdminKnowledge() {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [docId, setDocId] = useState<number | null>(null);
  const [reindexMsg, setReindexMsg] = useState("");

  async function uploadDoc() {
    if (!file) return;
    setUploading(true); setMessage("");
    const formData = new FormData();
    formData.append("file", file);
    const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
    const resp = await fetch(API_BASE + "/admin/knowledge/documents/upload", {
      method: "POST",
      headers: token ? { Authorization: "Bearer " + token } : {},
      body: formData,
    });
    const data = await resp.json();
    setUploading(false);
    if (data.code === 0) {
      setDocId(data.data.id);
      setMessage("uploaded: " + data.data.title + " (" + data.data.char_count + " chars)");
    } else {
      setMessage("Error: " + (data.message || "upload failed"));
    }
  }

  async function doReindex() {
    if (!docId) return;
    setReindexMsg("Reindexing...");
    const res = await apiFetch("/admin/knowledge/documents/" + docId + "/reindex", { method: "POST" });
    if (res.code === 0) {
      setReindexMsg("Done! " + res.data.chunk_count + " chunks, status: " + res.data.status);
    } else {
      setReindexMsg("Error: " + res.message);
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">知识库管理</h1>

      <Card className="mb-6">
        <CardContent className="p-6">
          <h2 className="font-medium mb-3">上传知识文档</h2>
          <p className="text-xs text-muted-foreground mb-3">
            支持 .txt 和 .md 文件。上传后点击 Reindex 生成向量，即可用于 AI 客服 RAG 检索。
          </p>
          <div className="flex gap-3 items-center mb-3">
            <Input type="file" accept=".txt,.md" onChange={e => setFile(e.target.files?.[0] || null)} className="max-w-xs text-xs" />
            <Button onClick={uploadDoc} disabled={!file || uploading}>
              {uploading ? "上传中..." : "上传文档"}
            </Button>
          </div>
          {message && <p className="text-sm text-green-600">{message}</p>}

          {docId && (
            <div className="mt-4 border-t pt-4">
              <p className="text-sm mb-2">文档已创建 (ID: {docId})，点击生成向量索引：</p>
              <Button onClick={doReindex} variant="secondary" size="sm">Reindex</Button>
              {reindexMsg && <p className="text-sm mt-2 text-blue-600">{reindexMsg}</p>}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
