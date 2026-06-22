"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { apiFetch } from "@/lib/api";

interface Session {
  id: string;
  user_id: number;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

interface Message {
  id: number;
  role: string;
  content: string;
  agent_name: string | null;
  intent: string | null;
  created_at: string;
}

export default function AdminTransferredPage() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [loading, setLoading] = useState(true);
  const [viewing, setViewing] = useState<Session | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);

  const fetchSessions = useCallback(async () => {
    const res = await apiFetch("/admin/chat/transferred");
    if (res.code === 0) setSessions(res.data?.items || []);
    setLoading(false);
  }, []);

  useEffect(() => { fetchSessions(); }, [fetchSessions]);

  async function viewSession(s: Session) {
    setViewing(s);
    const res = await apiFetch(`/admin/chat/sessions/${s.id}`);
    if (res.code === 0) setMessages(res.data?.messages || []);
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">转人工待处理</h1>

      {!loading && sessions.length === 0 ? (
        <p className="text-muted-foreground text-sm">暂无待处理的转人工请求</p>
      ) : (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div key={s.id} className="border rounded-lg p-4 flex items-center justify-between">
              <div>
                <p className="font-medium text-sm">{s.title}</p>
                <p className="text-xs text-muted-foreground">
                  {s.message_count} 条消息 · 用户ID:{s.user_id} · {s.updated_at?.slice(0, 19)}
                </p>
              </div>
              <div className="flex gap-2">
                <Badge variant="secondary">待处理</Badge>
                <Button size="sm" variant="outline" onClick={() => viewSession(s)}>
                  查看对话
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Dialog open={!!viewing} onOpenChange={(o) => { if (!o) setViewing(null); }}>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>对话历史 — {viewing?.title}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 mt-4">
            {messages.map((m) => (
              <div key={m.id} className={`p-3 rounded-lg text-sm ${
                m.role === "user" ? "bg-primary/10 ml-8" :
                m.role === "assistant" ? "bg-muted mr-8" :
                "bg-yellow-50 mx-8 text-center text-xs"
              }`}>
                {m.role === "system" && <span className="text-yellow-600 mr-2">【系统】</span>}
                <span className="whitespace-pre-wrap">{m.content}</span>
                {m.agent_name && (
                  <div className="text-xs text-muted-foreground mt-1">
                    {m.agent_name} · {m.intent}
                  </div>
                )}
              </div>
            ))}
            {messages.length === 0 && (
              <p className="text-center text-muted-foreground text-sm">暂无消息</p>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
