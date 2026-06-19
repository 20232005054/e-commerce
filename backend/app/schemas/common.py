"""统一响应 Schema"""
from typing import Any


class APIResponse(dict):
    """统一响应体 { code, message, data }"""
    def __init__(self, data: Any = None, code: int = 0, message: str = "ok"):
        # 如果 data 本身是 dict，合并；否则作为 data 字段
        body = {"code": code, "message": message}
        if isinstance(data, dict) and "code" not in data:
            body["data"] = data
        else:
            # 兼容直接传整个 body
            body.update(data or {})
        super().__init__(**body)
