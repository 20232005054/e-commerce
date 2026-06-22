"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const TOKEN_KEY = "auth_token";

export default function ChatPage() {
  const searchParams = useSearchParams();
  const contextProductId = searchParams.get("product_id") || "";
  const contextOrderId = searchParams.get("order_id") || "";

  const [sessions, setSessions] = useState<any[]>([]);
  const [activeSid, setActiveSid] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState("");
  const [sending, setSending] = useState(false);
  const [agentStatus, setAgentStatus] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const msgEndRef = useRef<HTMLDivElement>(null);

  const fetchSessions = useCallback(async () => {
    const res = await apiFetch("/chat/sessions");
    if (res.code === 0) setSessions(res.data || []);
  }, []);

  const fetchMessages = useCallback(async (sid: string) => {
    const res = await apiFetch(`/chat/sessions/${sid}`);
    if (res.code === 0 && res.data?.messages) setMessages(res.data.messages);
  }, []);

  useEffect(() => { fetchSessions(); }, [fetchSessions]);
  useEffect(() => { msgEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, streaming]);

  async function createSession() {
    const res = await apiFetch("/chat/sessions", { method: "POST" });
    if (res.code === 0) { await fetchSessions(); setActiveSid(res.data.session_id); setMessages([]); }
  }

  async function switchSession(sid: string) { setActiveSid(sid); await fetchMessages(sid); }

  async function deleteSession(sid: string) {
    await apiFetch(`/chat/sessions/${sid}`, { method: "DELETE" });
    if (activeSid === sid) { setActiveSid(null); setMessages([]); }
    await fetchSessions();
  }

  async function sendMessage() {
    if (!input.trim() || sending) return;
    let sid = activeSid;
    if (!sid) {
      const res = await apiFetch("/chat/sessions", { method: "POST" });
      if (res.code !== 0) return;
      sid = res.data.session_id; setActiveSid(sid); await fetchSessions();
    }
    const text = input;
    setMessages(prev => [...prev, { role: "user", content: text }]);
    setInput(""); setSending(true); setStreaming(""); setAgentStatus("");
    const token = typeof window !== "undefined" ? localStorage.getItem(TOKEN_KEY) : null;
    try {
      let apiUrl = `${API_BASE}/chat/sessions/${sid}/messages?content=${encodeURIComponent(text)}`;
      if (contextProductId) apiUrl += `&context_product_id=${contextProductId}`;
      if (contextOrderId) apiUrl += `&context_order_id=${contextOrderId}`;
      const resp = await fetch(apiUrl, {
        method: "POST", headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      const reader = resp.body?.getReader();
      if (!reader) { setSending(false); return; }
      const decoder = new TextDecoder(); let buf = ""; let ac = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split("\n"); buf = lines.pop() || "";
        for (let i = 0; i < lines.length; i++) {
          const line = lines[i].trim();
          if (!line || !line.startsWith("event:")) continue;
          const et = line.slice(6).trim();
          const dl = lines[i + 1]; let d: any = {};
          if (dl && dl.startsWith("data:")) { try { d = JSON.parse(dl.slice(5).trim()); } catch(e) {} i++; }
          if (et === "thinking") setAgentStatus(d.message || "思考中...");
          else if (et === "retrieving") {
            if (d.tool === "rag_search") setAgentStatus("搜索知识库...");
            else if (d.tool === "search_products") setAgentStatus("搜索商品...");
            else if (d.tool === "query_user_orders") setAgentStatus("查询订单...");
          } else if (et === "message" && d.token) { ac += d.token; setStreaming(ac); setAgentStatus(""); }
        }
      }
      if (ac) setMessages(prev => [...prev, { role: "assistant", content: ac }]);
      setStreaming("");
    } catch (e) { console.error("SSE error", e); }
    setSending(false); setAgentStatus(""); fetchSessions();
  }

  async function transferSession() {
    if (!activeSid) return;
    const reason = prompt("请简要描述您的问题，客服将尽快回复：");
    await apiFetch(`/chat/sessions/${activeSid}/transfer?reason=${encodeURIComponent(reason || "")}`, { method: "POST" });
    // Add a system message to the chat
    setMessages(prev => [...prev, { role: "system", content: "已转接人工客服，请描述您的问题，我们会尽快回复您。" }]);
  }

  const quickQs = ["我的订单什么时候发货？", "推荐一款手机", "如何退货？", "有什么优惠活动？"];

  return (
    <div className="flex h-[calc(100vh-8rem)] max-w-6xl mx-auto border rounded-lg overflow-hidden">
      <div className={sidebarOpen ? "w-64 border-r bg-muted/30 flex-shrink-0" : "w-0 border-r bg-muted/30 flex-shrink-0 overflow-hidden"}>
        <div className="p-3 flex flex-col h-full" style={{width:256}}>
          <Button className="w-full mb-3" size="sm" onClick={createSession}>+ 新对话</Button>
          <div className="flex-1 overflow-y-auto space-y-1">
            {sessions.map(s => (
              <div key={s.id} onClick={() => switchSession(s.id)} className={`p-2 rounded-md text-sm cursor-pointer flex justify-between group ${activeSid === s.id ? "bg-accent" : "hover:bg-accent/50"}`}>
                <span className="truncate text-xs">{s.title}</span>
                <button className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-red-500 text-xs" onClick={e => { e.stopPropagation(); deleteSession(s.id); }}>x</button>
              </div>
            ))}
          </div>
        </div>
      </div>
      <button className="w-6 bg-muted/50 hover:bg-muted flex items-center justify-center text-muted-foreground flex-shrink-0" onClick={() => setSidebarOpen(!sidebarOpen)}>
        {sidebarOpen ? "<" : ">"}
      </button>
      <div className="flex-1 flex flex-col min-w-0">
        <div className="flex-1 p-4 overflow-y-auto">
          {!activeSid && messages.length === 0 ? (
            <div className="flex items-center justify-center h-full text-muted-foreground">
              <div className="text-center">
                <p className="text-4xl mb-4">AI</p>
                <p className="text-lg font-medium mb-2">AI 智能客服</p>
                <p className="text-sm">点击左侧 新对话 开始咨询</p>
                <div className="mt-6 grid grid-cols-2 gap-2 text-xs">
                  {quickQs.map(q => <Card key={q} className="p-3 cursor-pointer hover:bg-accent" onClick={() => { setInput(q); }}>{q}</Card>)}
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4 max-w-2xl mx-auto">
              {messages.map((msg, i) => (
                <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-[80%] rounded-lg px-4 py-2 text-sm ${
                    msg.role === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-muted prose prose-sm max-w-none prose-headings:text-foreground prose-p:text-foreground prose-strong:text-foreground prose-li:text-foreground prose-a:text-primary"
                  }`}>
                    {msg.role === "assistant" ? (
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                    ) : (
                      <div className="whitespace-pre-wrap">{msg.content}</div>
                    )}
                    {msg.agent_name && <div className="text-xs opacity-50 mt-1">{msg.agent_name}</div>}
                  </div>
                </div>
              ))}
              {streaming && (
                <div className="flex justify-start">
                  <div className="max-w-[80%] rounded-lg px-4 py-2 text-sm bg-muted">
                    <div className="whitespace-pre-wrap">{streaming}<span className="inline-block w-2 h-4 bg-foreground animate-pulse ml-1" /></div>
                  </div>
                </div>
              )}
              {agentStatus && (
                <div className="flex justify-start">
                  <div className="text-xs text-muted-foreground bg-accent rounded-full px-3 py-1 animate-pulse">{agentStatus}</div>
                </div>
              )}
              <div ref={msgEndRef} />
            </div>
          )}
        </div>
        <div className="border-t p-3">
          {activeSid && (
            <div className="flex justify-end max-w-2xl mx-auto mb-2">
              <button onClick={transferSession}
                className="text-xs text-muted-foreground hover:text-red-500 transition-colors">
                转人工客服
              </button>
            </div>
          )}
          <div className="flex gap-2 max-w-2xl mx-auto">
            <Input value={input} onChange={e => setInput(e.target.value)}
              onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); } }}
              placeholder="输入问题..." disabled={sending} className="flex-1" />
            <Button onClick={sendMessage} disabled={sending || !input.trim()}>{sending ? "..." : "发送"}</Button>
          </div>
        </div>
      </div>
    </div>
  );
}
