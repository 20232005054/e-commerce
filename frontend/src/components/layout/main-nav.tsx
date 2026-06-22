"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { clearAuth, getUser, isLoggedIn, type UserInfo } from "@/lib/auth";
import { apiFetch } from "@/lib/api";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";
function imgUrl(p: string | null): string {
  if (!p) return "";
  return p.startsWith("http") ? p : BACKEND + p;
}

interface CatNode {
  id: number; name: string; slug: string; children: CatNode[];
}

export function MainNav() {
  const router = useRouter();
  const [user, setUser] = useState<UserInfo | null>(null);
  const [isAdmin, setIsAdmin] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [categories, setCategories] = useState<CatNode[]>([]);

  useEffect(() => {
    setMounted(true);
    if (isLoggedIn()) setUser(getUser());
    apiFetch("/categories").then((res) => {
      if (res.code === 0) setCategories(res.data || []);
    });
    apiFetch("/users/me").then((res) => {
      if (res.code === 0 && res.data?.role === "admin") setIsAdmin(true);
    });
    function onAuthChange() {
      if (isLoggedIn()) {
        const u = getUser(); setUser(u);
        apiFetch("/users/me").then((res) => {
          setIsAdmin(res.code === 0 && res.data?.role === "admin");
        });
      } else { setUser(null); setIsAdmin(false); }
    }
    window.addEventListener("auth-changed", onAuthChange);
    return () => window.removeEventListener("auth-changed", onAuthChange);
  }, []);

  function handleLogout() {
    clearAuth(); setUser(null); setIsAdmin(false);
    window.dispatchEvent(new Event("auth-changed"));
    router.push("/");
  }

  return (
    <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container mx-auto flex h-14 items-center px-4">
        <Link href="/" className="mr-4 flex items-center gap-2 font-bold text-lg">
          <span className="text-primary">AI</span><span>商城</span>
        </Link>

        {/* Category Nav with hover dropdown */}
        <nav className="hidden md:flex items-center">
          <Link href="/products" className="px-3 py-2 text-sm rounded-md hover:bg-accent hover:text-accent-foreground transition-colors font-medium">
            全部商品
          </Link>
          {categories.slice(0, 8).map((cat) => (
            <div key={cat.id} className="relative group">
              <Link
                href={`/products?category=${cat.slug}`}
                className="px-3 py-2 text-sm rounded-md hover:bg-accent hover:text-accent-foreground transition-colors block whitespace-nowrap"
              >
                {cat.name}
              </Link>
              {cat.children.length > 0 && (
                <div className="absolute left-0 top-full pt-1 hidden group-hover:block z-50">
                  <div className="bg-background border rounded-lg shadow-lg py-2 min-w-[140px]">
                    {cat.children.map((sub) => (
                      <Link
                        key={sub.id}
                        href={`/products?category=${sub.slug}`}
                        className="block px-4 py-2 text-sm hover:bg-accent whitespace-nowrap"
                      >
                        {sub.name}
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-3">
          <Link href="/cart" className="text-sm hover:text-primary transition-colors">购物车</Link>
          <Link href="/chat" className="text-sm hover:text-primary transition-colors">AI客服</Link>
          {!mounted ? <div className="w-16 h-8" /> : user ? (
            <div className="flex items-center gap-2">
              {isAdmin && <Link href="/admin"><Button variant="outline" size="sm" className="text-xs">管理后台</Button></Link>}
              <Link href="/profile" className="flex items-center gap-2 text-sm hover:text-primary transition-colors">
                <div className="w-10 h-10 rounded-full bg-accent overflow-hidden">
                  {user.avatar_url ? (
                    <img src={imgUrl(user.avatar_url)} alt="" className="w-full h-full object-cover" />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-xs">
                      {(user.nickname || user.username)[0]}
                    </div>
                  )}
                </div>
                {user.nickname || user.username}
              </Link>
              <Button variant="ghost" size="sm" onClick={handleLogout}>退出</Button>
            </div>
          ) : (
            <Link href="/login"><Button variant="outline" size="sm">登录</Button></Link>
          )}
        </div>
      </div>
    </header>
  );
}
