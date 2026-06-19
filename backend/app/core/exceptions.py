"""业务异常类（无外部依赖，安全）"""

class AppException(Exception):
    def __init__(self, code: int, message: str, detail: str | None = None):
        self.code = code
        self.message = message
        self.detail = detail

class NotFound(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(code=40400, message=message)

class DuplicateEntry(AppException):
    def __init__(self, message: str = "数据已存在"):
        super().__init__(code=40901, message=message)

class InvalidCredentials(AppException):
    def __init__(self, message: str = "用户名或密码错误"):
        super().__init__(code=40101, message=message)

class TokenExpired(AppException):
    def __init__(self):
        super().__init__(code=40102, message="Token 已过期")

class TokenInvalid(AppException):
    def __init__(self):
        super().__init__(code=40103, message="Token 无效")

class NotAuthenticated(AppException):
    def __init__(self):
        super().__init__(code=40104, message="请先登录")

class Forbidden(AppException):
    def __init__(self, message: str = "权限不足"):
        super().__init__(code=40300, message=message)

class InsufficientStock(AppException):
    def __init__(self, sku_id: int | None = None):
        msg = f"SKU {sku_id} 库存不足" if sku_id else "库存不足"
        super().__init__(code=40902, message=msg)
