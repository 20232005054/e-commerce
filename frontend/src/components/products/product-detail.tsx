"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { apiFetch } from "@/lib/api";

interface SkuItem {
  id: number;
  sku_code: string | null;
  spec_desc: string | null;
  price: number;
  original_price: number | null;
  stock: number;
  image_url: string | null;
}

interface AttrItem {
  attr_name: string;
  attr_value: string;
}

interface ImageItem {
  id: number;
  image_url: string;
  sort_order: number;
}

interface ReviewItem {
  id: number;
  rating: number;
  content: string | null;
  images: string[];
  user_nickname: string | null;
  reply_content: string | null;
  created_at: string | null;
}

const BACKEND_HOST = process.env.NEXT_PUBLIC_BACKEND_HOST || "http://localhost:8000";

function imgUrl(path: string | null): string {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return BACKEND_HOST + path;
}

export function ProductDetailInner({ productId }: { productId: number }) {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [product, setProduct] = useState<any>(null);
  const [selectedImage, setSelectedImage] = useState(0);
  const [selectedSku, setSelectedSku] = useState<SkuItem | null>(null);
  const [quantity, setQuantity] = useState(1);
  const [addingCart, setAddingCart] = useState(false);
  const [cartMessage, setCartMessage] = useState("");
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [ratingStats, setRatingStats] = useState<any>(null);
  const fetchProduct = useCallback(async () => {
    setLoading(true);
    setError("");
    const res = await apiFetch(`/products/${productId}`);
    if (res.code !== 0) {
      setError(res.message || "商品不存在");
      setLoading(false);
      return;
    }
    setProduct(res.data);
    if (res.data.skus?.length > 0) {
      setSelectedSku(res.data.skus[0]);
      setSelectedImage(0);
    }
    setLoading(false);
  }, [productId]);

  const fetchReviews = useCallback(async () => {
    const res = await apiFetch(`/products/${productId}/reviews`);
    if (res.code === 0) {
      setReviews(res.data?.items || []);
      setRatingStats(res.data?.rating_stats || null);
    }
  }, [productId]);

  // 评价表单
  const [showReviewForm, setShowReviewForm] = useState(false);
  const [reviewForm, setReviewForm] = useState({ order_id: 0, sku_id: 0, rating: 5, content: "", images: [] as string[], is_anonymous: false });
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewMsg, setReviewMsg] = useState("");
  const [uploadingReviewImg, setUploadingReviewImg] = useState(false);

  useEffect(() => {
    fetchProduct();
    fetchReviews();
  }, [fetchProduct, fetchReviews]);

  // 检查 URL 参数是否要打开评价表单
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("review") === "1") {
      const oid = Number(params.get("order_id"));
      const sid = Number(params.get("sku_id"));
      if (oid && sid) {
        setReviewForm(f => ({ ...f, order_id: oid, sku_id: sid }));
        setShowReviewForm(true);
      }
    }
  }, [product?.id]);

  async function submitReview() {
    if (!selectedSku) { setReviewMsg("请先选择要评价的规格"); return; }
    setSubmittingReview(true); setReviewMsg("");
    const res = await apiFetch(`/products/${productId}/reviews`, {
      method: "POST",
      body: JSON.stringify({
        order_id: reviewForm.order_id,
        sku_id: selectedSku.id,
        rating: reviewForm.rating,
        content: reviewForm.content,
        images: reviewForm.images,
        is_anonymous: reviewForm.is_anonymous,
      }),
    });
    setSubmittingReview(false);
    if (res.code === 0) {
      setReviewMsg("评价成功！");
      setTimeout(() => { setShowReviewForm(false); fetchReviews(); }, 1500);
    } else {
      setReviewMsg(res.message || "评价失败");
    }
  }

  // 自动轮播：每 5 秒切换到下一张图片
  useEffect(() => {
    const images = product?.images || [];
    const totalImages = (product?.main_image ? 1 : 0) + images.length;
    if (totalImages <= 1) return;
    const timer = setInterval(() => {
      setSelectedImage(i => (i + 1) % totalImages);
    }, 5000);
    return () => clearInterval(timer);
  }, [product?.main_image, product?.images]);

  async function handleAddToCart() {
    if (!selectedSku) return;
    setAddingCart(true);
    setCartMessage("");

    const res = await apiFetch("/cart/items", {
      method: "POST",
      body: JSON.stringify({ sku_id: selectedSku.id, quantity }),
    });
    setAddingCart(false);

    if (res.code === 0) {
      setCartMessage("✓ 已加入购物车");
      setTimeout(() => setCartMessage(""), 2000);
    } else {
      setCartMessage(res.message || "加入失败，请先登录");
    }
  }

  function handleBuyNow() {
    if (!selectedSku) return;
    handleAddToCart();
    router.push("/cart");
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <Skeleton className="aspect-square rounded-lg" />
          <div className="space-y-4">
            <Skeleton className="h-8 w-3/4" />
            <Skeleton className="h-6 w-1/2" />
            <Skeleton className="h-12 w-1/3" />
            <Skeleton className="h-24 w-full" />
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <p className="text-lg text-muted-foreground mb-4">{error}</p>
        <Link href="/products">
          <Button variant="outline">返回商品列表</Button>
        </Link>
      </div>
    );
  }

  const images: ImageItem[] = product.images || [];
  const skus: SkuItem[] = product.skus || [];
  const attrs: AttrItem[] = product.attrs || [];

  // 组合图片列表：主图 + 轮播图
  const allImages = product.main_image
    ? [product.main_image, ...images.map((i) => i.image_url)]
    : images.map((i) => i.image_url);

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Breadcrumb */}
      <div className="text-sm text-muted-foreground mb-6">
        <Link href="/" className="hover:text-primary">首页</Link>
        <span className="mx-2">/</span>
        <Link href="/products" className="hover:text-primary">全部商品</Link>
        <span className="mx-2">/</span>
        <span className="text-foreground">{product.title}</span>
      </div>

      {/* Main Section */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-12">
        {/* Left: Image Gallery */}
        <div>
          <div className="aspect-square bg-accent rounded-lg mb-4 flex items-center justify-center overflow-hidden">
            {allImages.length > 0 ? (
              <img
                src={imgUrl(allImages[selectedImage])}
                alt={product.title}
                className="w-full h-full object-cover"
              />
            ) : (
              <span className="text-muted-foreground">暂无图片</span>
            )}
          </div>
          {allImages.length > 1 && (
            <div className="flex gap-2 overflow-x-auto">
              {allImages.map((url, i) => (
                <button
                  key={i}
                  onClick={() => setSelectedImage(i)}
                  className={`w-16 h-16 rounded-md flex-shrink-0 overflow-hidden border-2 transition-colors ${
                    i === selectedImage ? "border-primary" : "border-transparent"
                  }`}
                >
                  <img src={imgUrl(url)} alt="" className="w-full h-full object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Right: Info */}
        <div className="space-y-6">
          {/* Title */}
          <div>
            <h1 className="text-2xl font-bold mb-1">{product.title}</h1>
            {product.subtitle && (
              <p className="text-muted-foreground">{product.subtitle}</p>
            )}
          </div>

          {/* Tags */}
          <div className="flex gap-2 flex-wrap">
            {product.is_new && <Badge variant="secondary">新品</Badge>}
            {product.is_recommended && <Badge variant="secondary">推荐</Badge>}
            <span className="text-xs text-muted-foreground">
              已售 {product.sales_count} 件
            </span>
          </div>

          {/* Price */}
          <div className="bg-red-50 rounded-lg p-4">
            <span className="text-3xl font-bold text-red-500">
              ¥{selectedSku ? selectedSku.price.toFixed(2) : product.min_price}
            </span>
            {selectedSku?.original_price && selectedSku.original_price > selectedSku.price && (
              <span className="text-sm text-muted-foreground line-through ml-2">
                ¥{selectedSku.original_price.toFixed(2)}
              </span>
            )}
          </div>

          {/* SKU Selector */}
          {skus.length > 0 && (
            <div>
              <h3 className="text-sm font-medium mb-2">规格选择</h3>
              <div className="flex flex-wrap gap-2">
                {skus.map((sku) => (
                  <button
                    key={sku.id}
                    onClick={() => setSelectedSku(sku)}
                    disabled={sku.stock <= 0}
                    className={`px-4 py-2 text-sm rounded-md border transition-colors ${
                      selectedSku?.id === sku.id
                        ? "border-primary bg-primary/10 text-primary"
                        : sku.stock <= 0
                        ? "border-muted text-muted-foreground line-through cursor-not-allowed"
                        : "border-input hover:border-primary"
                    }`}
                  >
                    {sku.spec_desc || "默认"}
                    {sku.stock <= 0 && " (缺货)"}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Stock + Quantity */}
          {selectedSku && (
            <div className="space-y-2">
              <p className="text-sm text-muted-foreground">
                库存: {selectedSku.stock > 0 ? `${selectedSku.stock} 件` : "缺货"}
              </p>
              <div className="flex items-center gap-2">
                <span className="text-sm">数量:</span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={quantity <= 1}
                  onClick={() => setQuantity((q) => q - 1)}
                >
                  -
                </Button>
                <span className="w-8 text-center">{quantity}</span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={quantity >= (selectedSku.stock || 1)}
                  onClick={() => setQuantity((q) => q + 1)}
                >
                  +
                </Button>
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-4">
            <Button
              size="lg"
              className="flex-1"
              disabled={!selectedSku || selectedSku.stock <= 0 || addingCart}
              onClick={handleAddToCart}
            >
              {addingCart ? "添加中..." : cartMessage || "加入购物车"}
            </Button>
            <Button
              size="lg"
              variant="secondary"
              className="flex-1"
              disabled={!selectedSku || selectedSku.stock <= 0}
              onClick={handleBuyNow}
            >
              立即购买
            </Button>
          </div>

          {/* Category & Brand */}
          <div className="text-sm text-muted-foreground space-y-1">
            <p>分类: {product.category_name}</p>
            {product.brand_name && <p>品牌: {product.brand_name}</p>}
          </div>

          {/* Chat link */}
          <Link href={`/chat?product_id=${product.id}`}>
            <Button variant="outline" size="sm" className="w-full">
              🤖 咨询客服关于此商品
            </Button>
          </Link>
        </div>
      </div>

      {/* Tabs: Description / Specs / Reviews */}
      <Tabs defaultValue="description" className="max-w-4xl">
        <TabsList className="w-full justify-start">
          <TabsTrigger value="description">商品描述</TabsTrigger>
          <TabsTrigger value="specs">规格参数</TabsTrigger>
          <TabsTrigger value="reviews">
            评价 ({reviews.length})
            {ratingStats && <span className="ml-1 text-yellow-500">★ {ratingStats.avg}</span>}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="description" className="mt-4">
          {product.description ? (
            <div className="prose max-w-none text-sm">{product.description}</div>
          ) : (
            <p className="text-muted-foreground text-sm">暂无商品描述</p>
          )}
          {product.detail_html && (
            <div
              className="prose max-w-none mt-4"
              dangerouslySetInnerHTML={{ __html: product.detail_html }}
            />
          )}
        </TabsContent>

        <TabsContent value="specs" className="mt-4">
          {attrs.length > 0 ? (
            <div className="border rounded-lg divide-y">
              {attrs.map((attr, i) => (
                <div key={i} className="flex px-4 py-3 text-sm">
                  <span className="w-32 text-muted-foreground flex-shrink-0">
                    {attr.attr_name}
                  </span>
                  <span>{attr.attr_value}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-muted-foreground text-sm">暂无规格参数</p>
          )}
        </TabsContent>

        <TabsContent value="reviews" className="mt-4">
          {ratingStats && (
            <div className="flex items-center gap-4 mb-6 p-4 bg-accent rounded-lg">
              <div className="text-center">
                <div className="text-3xl font-bold text-yellow-500">{ratingStats.avg}</div>
                <div className="text-xs text-muted-foreground">综合评分</div>
              </div>
              <div className="flex-1 space-y-1">
                {[5, 4, 3, 2, 1].map((star) => (
                  <div key={star} className="flex items-center gap-2 text-xs">
                    <span className="w-4">{star}★</span>
                    <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                      <div
                        className="h-full bg-yellow-400 rounded-full transition-all"
                        style={{
                          width: `${ratingStats.counts?.[String(star)]
                            ? (ratingStats.counts[String(star)] / Math.max(1, reviews.length)) * 100
                            : 0}%`,
                        }}
                      />
                    </div>
                    <span className="w-6 text-muted-foreground">
                      {ratingStats.counts?.[String(star)] || 0}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
          {reviews.length > 0 ? (
            <div className="space-y-4">
              {reviews.map((r) => (
                <Card key={r.id}>
                  <CardContent className="p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <span className="text-yellow-500">
                        {"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}
                      </span>
                      <span className="text-sm text-muted-foreground">
                        {r.user_nickname || "匿名用户"}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {r.created_at?.slice(0, 10)}
                      </span>
                    </div>
                    {r.content && (
                      <p className="text-sm">{r.content}</p>
                    )}
                    {r.images?.length > 0 && (
                      <div className="flex gap-2 mt-2">
                        {r.images.map((img, i) => (
                          <img
                            key={i}
                            src={imgUrl(img)}
                            alt=""
                            className="w-16 h-16 rounded object-cover"
                          />
                        ))}
                      </div>
                    )}
                    {r.reply_content && (
                      <div className="mt-2 p-3 bg-accent rounded-md text-sm">
                        <span className="text-primary font-medium">商家回复: </span>
                        {r.reply_content}
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <p className="text-muted-foreground text-sm">暂无评价</p>
          )}

          {/* 发表评价 */}
          {!showReviewForm ? (
            <div className="mt-6 pt-4 border-t">
              <Button variant="outline" size="sm" onClick={() => setShowReviewForm(true)}>
                ✍️ 发表评价
              </Button>
            </div>
          ) : (
            <div className="mt-6 pt-4 border-t">
              <h4 className="text-sm font-medium mb-3">发表评价</h4>
              <div className="space-y-4">
                <div>
                  <label className="text-xs mb-1 block">评分</label>
                  <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map(star => (
                      <button key={star} onClick={() => setReviewForm({ ...reviewForm, rating: star })}
                        className={`text-2xl ${star <= reviewForm.rating ? "text-yellow-400" : "text-muted"}`}>
                        ★
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="text-xs mb-1 block">评价内容（选填）</label>
                  <textarea value={reviewForm.content} onChange={e => setReviewForm({ ...reviewForm, content: e.target.value })}
                    className="w-full border rounded-md p-2 text-sm min-h-[80px]" placeholder="写下您的使用感受..." />
                </div>
                <div>
                  <label className="text-xs mb-1 block">图片（选填）</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {reviewForm.images.map((url, i) => (
                      <div key={i} className="relative w-16 h-16 rounded overflow-hidden border">
                        <img src={imgUrl(url)} alt="" className="w-full h-full object-cover" />
                        <button className="absolute top-0 right-0 bg-red-500 text-white text-xs w-4 h-4 flex items-center justify-center rounded-full"
                          onClick={() => {
                            const arr = [...reviewForm.images]; arr.splice(i, 1); setReviewForm({ ...reviewForm, images: arr });
                          }}>x</button>
                      </div>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <Input value={reviewForm.images[reviewForm.images.length - 1] || ""} onChange={e => {
                      if (e.target.value && reviewForm.images.length > 0 && reviewForm.images[reviewForm.images.length - 1] === "") {
                        const arr = [...reviewForm.images]; arr[arr.length - 1] = e.target.value; setReviewForm({ ...reviewForm, images: arr });
                      }
                    }} placeholder="或粘贴图片URL" className="text-xs flex-1" />
                    <input type="file" accept="image/*" className="hidden" id="review-img-upload"
                      onChange={async e => {
                        const f = e.target.files?.[0]; if (!f) return;
                        setUploadingReviewImg(true);
                        const fd = new FormData(); fd.append("file", f);
                        const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
                        const resp = await fetch((process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api") + "/admin/upload/image", {
                          method: "POST", headers: token ? { Authorization: "Bearer " + token } : {}, body: fd,
                        });
                        const d = await resp.json();
                        if (d.code === 0) setReviewForm({ ...reviewForm, images: [...reviewForm.images, d.data.url] });
                        setUploadingReviewImg(false);
                      }} />
                    <Button variant="outline" size="sm" disabled={uploadingReviewImg}
                      onClick={() => document.getElementById("review-img-upload")?.click()}>
                      {uploadingReviewImg ? "..." : "上传"}
                    </Button>
                  </div>
                </div>
                <label className="flex items-center gap-2 text-xs cursor-pointer">
                  <input type="checkbox" checked={reviewForm.is_anonymous}
                    onChange={e => setReviewForm({ ...reviewForm, is_anonymous: e.target.checked })} className="w-4 h-4" />
                  匿名评价
                </label>
                {reviewMsg && <p className={`text-xs ${reviewMsg.includes("成功") ? "text-green-600" : "text-red-500"}`}>{reviewMsg}</p>}
                <div className="flex gap-2">
                  <Button size="sm" onClick={submitReview} disabled={submittingReview}>
                    {submittingReview ? "提交中..." : "提交评价"}
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => setShowReviewForm(false)}>取消</Button>
                </div>
              </div>
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
