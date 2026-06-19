"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { clearAuth, getUser, isLoggedIn, type UserInfo } from "@/lib/auth";

const categories = [
  { label: "手机数码", href: "/category/phone-digital" },
  { label: "电脑办公", href: "/category/computer-office" },
  { label: "家用电器", href: "/category/home-appliance" },
  { label: "服饰鞋包", href: "/category/fashion" },
  { label: "食品生鲜", href: "/category/food" },
];

export function MainNav() {
  const router = useRouter();
  const [user, setUser] = useState<UserInfo | null>(null);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    if (isLoggedIn()) {
      setUser(getUser());
    }

    // 监听登录/登出事件（跨页面状态同步）
    function onAuthChange() {
      if (isLoggedIn()) {
        setUser(getUser());
      } else {
        setUser(null);
      }
    }
    window.addEventListener("auth-changed", onAuthChange);
    return () => window.removeEventListener("auth-changed", onAuthChange);
  }, []);

  function handleLogout() {
    clearAuth();
    setUser(null);
    window.dispatchEvent(new Event("auth-changed"));
    router.push("/");
  }

  return (
    <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container mx-auto flex h-14 items-center px-4">
        {/* Logo */}
        <Link href="/" className="mr-8 flex items-center gap-2 font-bold text-lg">
          <span className="text-primary">AI</span>
          <span>商城</span>
        </Link>

        {/* Category Nav */}
        <nav className="hidden md:flex items-center gap-1">
          {categories.map((cat) => (
            <Link
              key={cat.href}
              href={cat.href}
              className="px-3 py-2 text-sm rounded-md hover:bg-accent hover:text-accent-foreground transition-colors"
            >
              {cat.label}
            </Link>
          ))}
        </nav>

        {/* Right */}
        <div className="ml-auto flex items-center gap-4">
          <Link href="/cart" className="text-sm hover:text-primary transition-colors">
            购物车
          </Link>
          <Link href="/chat" className="text-sm hover:text-primary transition-colors">
            AI客服
          </Link>

          {!mounted ? (
            <div className="w-16 h-8" />
          ) : user ? (
            <div className="flex items-center gap-3">
              <Link href="/profile" className="text-sm hover:text-primary transition-colors">
                {user.nickname || user.username}
              </Link>
              <Button variant="ghost" size="sm" onClick={handleLogout}>
                退出
              </Button>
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
