"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Button } from "@/components/ui/button";

const NAV = [
  { label: "商品管理", href: "/admin/products" },
  { label: "分类管理", href: "/admin/categories" },
  { label: "品牌管理", href: "/admin/brands" },
  { label: "订单管理", href: "/admin/orders" },
  { label: "转人工待处理", href: "/admin/chat-transferred" },
  { label: "知识库", href: "/admin/knowledge" },
];

export function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex h-[calc(100vh-4rem)] max-w-7xl mx-auto">
      {/* Sidebar */}
      <div className="w-48 border-r bg-muted/30 flex-shrink-0 p-3">
        <h2 className="font-bold text-sm mb-3 px-2">管理后台</h2>
        <nav className="space-y-1">
          {NAV.map((item) => (
            <Link key={item.href} href={item.href}>
              <Button
                variant={pathname.startsWith(item.href) ? "default" : "ghost"}
                size="sm"
                className="w-full justify-start text-xs"
              >
                {item.label}
              </Button>
            </Link>
          ))}
        </nav>
      </div>
      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6">{children}</div>
    </div>
  );
}
