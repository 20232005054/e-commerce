"""意图关键词匹配表"""

INTENT_PATTERNS: dict[str, list[str]] = {
    "order_query": [
        "订单", "发货", "物流", "快递", "到哪", "什么时候到",
        "还没收到", "查单", "运单", "配送", "买了", "买的东西",
        "到货", "没收到", "多长时间", "几天", "大概多久",
        "还没发", "已发货", "到哪里了", "快递号", "单号",
        "什么时候发", "还不到", "物流信息",
        "订单状态", "查订单", "帮我查",
    ],
    "product_query": [
        "多少钱", "价格", "参数", "配置", "有没有", "有货",
        "推荐", "哪个好", "区别", "对比", "颜色", "尺寸",
        "还有吗", "下架", "新款", "最新", "打折", "优惠",
        "介绍", "什么样", "怎样", "性能", "功能", "续航",
        "内存", "存储", "芯片", "屏幕", "电池", "摄像头",
        "库存", "没了", "卖完了", "有卖", "还有什么",
    ],
    "after_sales": [
        "退货", "退款", "换货", "保修", "维修", "投诉",
        "坏了", "不满意", "退钱", "申请退", "怎么退",
        "质量问题", "瑕疵", "破损", "少了", "发错",
        "退款流程", "退货流程", "多久到账", "退到哪里",
        "售后", "客服", "人工",
    ],
    "faq": [
        "怎么", "如何", "政策", "流程", "规则", "什么时候能",
        "多久", "支持", "可以吗", "行不行", "能不能",
        "包邮吗", "免运费", "运费", "优惠券", "怎么用",
    ],
}


def quick_match(message: str) -> tuple[str | None, float]:
    """关键词快速匹配，返回 (intent, confidence)"""
    scores: dict[str, int] = {}
    for intent, keywords in INTENT_PATTERNS.items():
        hits = sum(1 for kw in keywords if kw in message)
        if hits > 0:
            scores[intent] = hits

    if not scores:
        return None, 0.0

    best = max(scores, key=lambda k: scores[k])
    confidence = min(scores[best] * 0.25, 0.95)  # 每个命中 +0.25, 上限 0.95
    return best, confidence
