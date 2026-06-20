"use client";

import { Suspense } from "react";
import { useParams } from "next/navigation";
import { ProductDetailInner } from "@/components/products/product-detail";

export default function ProductDetailPage() {
  const params = useParams();
  const id = Number(params.id);

  return (
    <Suspense fallback={<div className="container mx-auto px-4 py-8">加载中...</div>}>
      <ProductDetailInner productId={id} />
    </Suspense>
  );
}
