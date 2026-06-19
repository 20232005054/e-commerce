"""统一响应 Schema"""
from typing import Any


def APIResponse(data: Any = None, code: int = 0, message: str = "ok") -> dict:
    """构建 { code, message, data } 响应体"""
    body: dict = {"code": code, "message": message}
    if data is not None:
        body["data"] = data
    return body
