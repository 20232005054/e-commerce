"use client";

import Link from "next/link";

export function MainNav() {
  const categories = [
    { label: "手机数码", href: "/category/phone-digital" },
    { label: "电脑办公", href: "/category/computer-office" },
    { label: "家用电器", href: "/category/home-appliance" },
    { label: "服饰鞋包", href: "/category/fashion" },
    { label: "食品生鲜", href: "/category/food" },
  ];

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
          <Link
            href="/cart"
            className="text-sm hover:text-primary transition-colors"
          >
            购物车
          </Link>
          <Link
            href="/login"
            className="text-sm hover:text-primary transition-colors"
          >
            登录
          </Link>
        </div>
      </div>
    </header>
  );
}
