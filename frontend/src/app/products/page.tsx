"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ProductListInner } from "@/components/products/product-list";

export default function ProductsPage() {
  return (
    <Suspense fallback={<div className="container mx-auto px-4 py-8">加载中...</div>}>
      <ProductListInner />
    </Suspense>
  );
}
