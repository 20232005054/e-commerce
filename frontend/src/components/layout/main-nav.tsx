"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { clearAuth, getUser, isLoggedIn, type UserInfo } from "@/lib/auth";
import { apiFetch } from "@/lib/api";

export function MainNav() {
  const router = useRouter();
  const [user, setUser] = useState<UserInfo | null>(null);
  const [isAdmin, setIsAdmin] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [categories, setCategories] = useState<{ id: number; name: string; slug: string }[]>([]);

  useEffect(() => {
    setMounted(true);
    if (isLoggedIn()) {
      setUser(getUser());
    }
    // 获取分类
    apiFetch("/categories?level=1").then((res) => {
      if (res.code === 0) setCategories(res.data || []);
    });
    // 检查是否 admin
    apiFetch("/users/me").then((res) => {
      if (res.code === 0 && res.data?.role === "admin") setIsAdmin(true);
    });

    function onAuthChange() {
      if (isLoggedIn()) {
        const u = getUser();
        setUser(u);
        apiFetch("/users/me").then((res) => {
          if (res.code === 0 && res.data?.role === "admin") setIsAdmin(true);
          else setIsAdmin(false);
        });
      } else {
        setUser(null); setIsAdmin(false);
      }
    }
    window.addEventListener("auth-changed", onAuthChange);
    return () => window.removeEventListener("auth-changed", onAuthChange);
  }, []);

  function handleLogout() {
    clearAuth();
    setUser(null);
    setIsAdmin(false);
    window.dispatchEvent(new Event("auth-changed"));
    router.push("/");
  }

  return (
    <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container mx-auto flex h-14 items-center px-4">
        <Link href="/" className="mr-6 flex items-center gap-2 font-bold text-lg">
          <span className="text-primary">AI</span>
          <span>商城</span>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {(categories.length > 0 ? categories : [
            { id: 0, name: "全部商品", slug: "" }
          ]).slice(0, 6).map((cat) => (
            <Link key={cat.id} href={cat.slug ? `/products?category=${cat.slug}` : "/products"}
              className="px-3 py-2 text-sm rounded-md hover:bg-accent hover:text-accent-foreground transition-colors">
              {cat.name}
            </Link>
          ))}
        </nav>

        <Link href="/products" className="hidden md:block px-3 py-2 text-sm text-muted-foreground hover:text-primary transition-colors ml-1">
          更多 →
        </Link>

        <div className="ml-auto flex items-center gap-3">
          <Link href="/cart" className="text-sm hover:text-primary transition-colors">购物车</Link>
          <Link href="/chat" className="text-sm hover:text-primary transition-colors">AI客服</Link>

          {!mounted ? (
            <div className="w-16 h-8" />
          ) : user ? (
            <div className="flex items-center gap-2">
              {isAdmin && (
                <Link href="/admin">
                  <Button variant="outline" size="sm" className="text-xs">管理后台</Button>
                </Link>
              )}
              <Link href="/profile" className="text-sm hover:text-primary transition-colors">
                {user.nickname || user.username}
              </Link>
              <Button variant="ghost" size="sm" onClick={handleLogout}>退出</Button>
            </div>
          ) : (
            <Link href="/login">
              <Button variant="outline" size="sm">登录</Button>
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
