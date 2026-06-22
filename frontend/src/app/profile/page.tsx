"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { apiFetch } from "@/lib/api";
import { getUser } from "@/lib/auth";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";

function imgUrl(p: string | null): string {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

interface Address {
  id: number;
  receiver_name: string;
  receiver_phone: string;
  province: string;
  city: string;
  district: string;
  detail: string;
  address_tag: string | null;
  is_default: boolean;
}

interface Profile {
  username: string;
  email: string;
  nickname: string | null;
  avatar_url: string | null;
  gender: number;
  birthday: string | null;
  created_at: string;
}

export default function ProfilePage() {
  const user = getUser();

  const [profile, setProfile] = useState<Profile | null>(null);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [loading, setLoading] = useState(true);

  // Edit profile
  const [editOpen, setEditOpen] = useState(false);
  const [editForm, setEditForm] = useState({ nickname: "", gender: 0, avatar_url: "" });

  // Address dialog
  const [addrOpen, setAddrOpen] = useState(false);
  const [addrForm, setAddrForm] = useState({
    receiver_name: "", receiver_phone: "",
    province: "", city: "", district: "", detail: "",
    is_default: false,
  });
  const [editingAddr, setEditingAddr] = useState<Address | null>(null);

  const fetchData = useCallback(async () => {
    const [profileRes, addrRes] = await Promise.all([
      apiFetch("/users/me"),
      apiFetch("/users/me/addresses"),
    ]);
    if (profileRes.code === 0) setProfile(profileRes.data);
    if (addrRes.code === 0) setAddresses(addrRes.data || []);
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  async function handleUpdateProfile() {
    await apiFetch("/users/me", {
      method: "PUT",
      body: JSON.stringify(editForm),
    });
    // 同步更新 localStorage 中的用户信息（导航栏会用到）
    const meRes = await apiFetch("/users/me");
    if (meRes.code === 0) {
      const token = localStorage.getItem("auth_token");
      if (token) {
        const u = meRes.data;
        localStorage.setItem("auth_user", JSON.stringify({
          id: u.id, username: u.username,
          nickname: u.nickname, avatar_url: u.avatar_url,
        }));
      }
    }
    window.dispatchEvent(new Event("auth-changed"));
    await fetchData();
    setEditOpen(false);
  }

  async function handleSaveAddress() {
    if (editingAddr) {
      await apiFetch(`/users/me/addresses/${editingAddr.id}`, {
        method: "PUT",
        body: JSON.stringify(addrForm),
      });
    } else {
      await apiFetch("/users/me/addresses", {
        method: "POST",
        body: JSON.stringify(addrForm),
      });
    }
    await fetchData();
    setAddrOpen(false);
    setEditingAddr(null);
    setAddrForm({ receiver_name: "", receiver_phone: "", province: "", city: "", district: "", detail: "", is_default: false });
  }

  function openEditAddr(addr?: Address) {
    if (addr) {
      setEditingAddr(addr);
      setAddrForm({
        receiver_name: addr.receiver_name, receiver_phone: addr.receiver_phone,
        province: addr.province, city: addr.city, district: addr.district,
        detail: addr.detail, is_default: addr.is_default,
      });
    } else {
      setEditingAddr(null);
      setAddrForm({ receiver_name: "", receiver_phone: "", province: "", city: "", district: "", detail: "", is_default: false });
    }
    setAddrOpen(true);
  }

  async function deleteAddress(id: number) {
    if (!confirm("确定删除此地址？")) return;
    await apiFetch(`/users/me/addresses/${id}`, { method: "DELETE" });
    await fetchData();
  }

  async function setDefaultAddress(id: number) {
    await apiFetch(`/users/me/addresses/${id}/default`, { method: "PUT" });
    await fetchData();
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <h1 className="text-2xl font-bold mb-6">个人中心</h1>
        <Skeleton className="h-32 mb-4" />
        <Skeleton className="h-48" />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl">
      <h1 className="text-2xl font-bold mb-6">个人中心</h1>

      {/* Profile Card */}
      <Card className="mb-6">
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-4">
              <div className="w-35 h-35 rounded-full bg-accent flex items-center justify-center text-3xl overflow-hidden">
                {profile?.avatar_url ? (
                  <img src={imgUrl(profile.avatar_url)} alt="" className="w-full h-full object-cover" />
                ) : (
                  profile?.nickname?.[0] || user?.username?.[0] || "?"
                )}
              </div>
              <div>
                <h2 className="text-lg font-semibold">{profile?.nickname || profile?.username}</h2>
                <p className="text-sm text-muted-foreground">{profile?.email}</p>
              </div>
            </div>
            <Dialog open={editOpen} onOpenChange={(o) => { setEditOpen(o); if (o) setEditForm({ nickname: profile?.nickname || "", gender: profile?.gender || 0, avatar_url: profile?.avatar_url || "" }); }}>
              <DialogTrigger className="inline-flex items-center justify-center rounded-md border px-4 py-2 text-sm font-medium hover:bg-accent transition-colors">
                编辑资料
              </DialogTrigger>
              <DialogContent>
                <DialogHeader><DialogTitle>编辑个人资料</DialogTitle></DialogHeader>
                <div className="space-y-4 mt-4">
                  <div>
                    <Label>头像</Label>
                    <div className="flex items-center gap-3 mt-2">
                      <div className="w-12 h-12 rounded-full bg-accent overflow-hidden">
                        {editForm.avatar_url ? (
                          <img src={imgUrl(editForm.avatar_url)} alt="" className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-lg">
                            {profile?.nickname?.[0] || user?.username?.[0] || "?"}
                          </div>
                        )}
                      </div>
                      <div className="flex-1 flex gap-2">
                        <Input value={editForm.avatar_url || ""} placeholder="头像URL或上传"
                          onChange={(e) => setEditForm({ ...editForm, avatar_url: e.target.value })} className="text-xs" />
                        <input type="file" accept="image/*" className="hidden" id="avatar-upload"
                          onChange={async (e) => {
                            const f = e.target.files?.[0]; if (!f) return;
                            const fd = new FormData(); fd.append("file", f);
                            const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
                            const resp = await fetch(API_BASE + "/admin/upload/image", {
                              method: "POST", headers: token ? { Authorization: "Bearer " + token } : {}, body: fd,
                            });
                            const d = await resp.json();
                            if (d.code === 0) setEditForm({ ...editForm, avatar_url: d.data.url });
                          }} />
                        <Button variant="outline" size="sm"
                          onClick={() => document.getElementById("avatar-upload")?.click()}>上传</Button>
                      </div>
                    </div>
                  </div>
                  <div>
                    <Label>昵称</Label>
                    <Input value={editForm.nickname}
                      onChange={(e) => setEditForm({ ...editForm, nickname: e.target.value })} />
                  </div>
                  <div>
                    <Label>性别</Label>
                    <div className="flex gap-3 mt-2">
                      {[
                        { value: 0, label: "保密" },
                        { value: 1, label: "男" },
                        { value: 2, label: "女" },
                      ].map((opt) => (
                        <Button key={opt.value}
                          variant={editForm.gender === opt.value ? "default" : "outline"} size="sm"
                          onClick={() => setEditForm({ ...editForm, gender: opt.value })}>
                          {opt.label}
                        </Button>
                      ))}
                    </div>
                  </div>
                  <Button className="w-full" onClick={handleUpdateProfile}>保存</Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>
          <div className="text-sm text-muted-foreground space-y-1">
            <p>用户名: {profile?.username}</p>
            <p>注册时间: {profile?.created_at?.slice(0, 10)}</p>
          </div>
        </CardContent>
      </Card>

      {/* Quick Links */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <Link href="/orders">
          <Card className="p-4 text-center hover:shadow-md transition-shadow cursor-pointer">
            <p className="text-2xl mb-1">📋</p>
            <p className="text-sm">我的订单</p>
          </Card>
        </Link>
        <Link href="/favorites">
          <Card className="p-4 text-center hover:shadow-md transition-shadow cursor-pointer">
            <p className="text-2xl mb-1">❤️</p>
            <p className="text-sm">我的收藏</p>
          </Card>
        </Link>
        <Link href="/chat">
          <Card className="p-4 text-center hover:shadow-md transition-shadow cursor-pointer">
            <p className="text-2xl mb-1">🤖</p>
            <p className="text-sm">AI 客服</p>
          </Card>
        </Link>
      </div>

      {/* Addresses */}
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">收货地址</h2>
            <Button variant="outline" size="sm" onClick={() => openEditAddr()}>+ 新增</Button>
          </div>

          {addresses.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-8">暂无地址，点击上方新增</p>
          ) : (
            <div className="space-y-3">
              {addresses.map((addr) => (
                <div key={addr.id} className="p-3 border rounded-lg">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="font-medium text-sm">
                        {addr.receiver_name} <span className="text-muted-foreground ml-2">{addr.receiver_phone}</span>
                      </p>
                      <p className="text-sm text-muted-foreground mt-1">
                        {addr.province} {addr.city} {addr.district} {addr.detail}
                      </p>
                    </div>
                    <div className="flex gap-1 flex-shrink-0 ml-2">
                      {addr.is_default && <Badge variant="secondary" className="text-xs">默认</Badge>}
                      {addr.address_tag && <Badge variant="outline" className="text-xs">{addr.address_tag}</Badge>}
                    </div>
                  </div>
                  <div className="flex gap-2 mt-3">
                    <Button variant="ghost" size="sm" onClick={() => openEditAddr(addr)}>编辑</Button>
                    {!addr.is_default && (
                      <Button variant="ghost" size="sm" onClick={() => setDefaultAddress(addr.id)}>设为默认</Button>
                    )}
                    <Button variant="ghost" size="sm" className="text-red-500" onClick={() => deleteAddress(addr.id)}>删除</Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Address Form Dialog */}
      <Dialog open={addrOpen} onOpenChange={setAddrOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editingAddr ? "编辑地址" : "新增地址"}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 mt-4">
            <div className="grid grid-cols-2 gap-3">
              <div><Label>收货人</Label><Input value={addrForm.receiver_name} onChange={(e) => setAddrForm({ ...addrForm, receiver_name: e.target.value })} /></div>
              <div><Label>手机号</Label><Input value={addrForm.receiver_phone} onChange={(e) => setAddrForm({ ...addrForm, receiver_phone: e.target.value })} /></div>
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div><Label>省</Label><Input value={addrForm.province} onChange={(e) => setAddrForm({ ...addrForm, province: e.target.value })} /></div>
              <div><Label>市</Label><Input value={addrForm.city} onChange={(e) => setAddrForm({ ...addrForm, city: e.target.value })} /></div>
              <div><Label>区</Label><Input value={addrForm.district} onChange={(e) => setAddrForm({ ...addrForm, district: e.target.value })} /></div>
            </div>
            <div><Label>详细地址</Label><Input value={addrForm.detail} onChange={(e) => setAddrForm({ ...addrForm, detail: e.target.value })} /></div>
            <Button className="w-full" onClick={handleSaveAddress}>保存</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
