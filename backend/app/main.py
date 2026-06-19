"""
FastAPI 应用入口
"""
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api import admin, auth, cart, chat, coupons, favorites, orders, payments, products, reviews, user
from app.core.config import settings
from app.core.database import async_engine
from app.core.exceptions import AppException
from app.core.redis import close_redis
from app.schemas.common import APIResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        print("[OK] Database connected")
    except Exception as e:
        print(f"[FAIL] Database connection failed: {e}")
    yield
    await async_engine.dispose()
    await close_redis()
    print("[OK] Resources cleaned up")


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由注册
app.include_router(auth.router)
app.include_router(user.router)
app.include_router(products.router)
app.include_router(favorites.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(coupons.router)
app.include_router(reviews.router)
app.include_router(admin.router)
app.include_router(chat.router)

# 静态文件（图片上传）
uploads_path = Path(__file__).resolve().parent.parent / "uploads"
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(uploads_path)), name="static")


# 全局异常处理
@app.exception_handler(AppException)
async def handle_app_exception(request: Request, exc: AppException):
    return JSONResponse(status_code=200, content={
        "code": exc.code, "message": exc.message, "detail": exc.detail,
    })


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    errors = []
    for e in exc.errors():
        errors.append({"field": ".".join(str(loc) for loc in e["loc"]), "message": e["msg"]})
    return JSONResponse(status_code=200, content={
        "code": 40000, "message": "参数校验失败", "detail": errors,
    })


@app.exception_handler(Exception)
async def handle_general(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={
        "code": 50000, "message": "服务器内部错误",
        "detail": str(exc) if settings.APP_DEBUG else None,
    })


# 健康检查
@app.get("/api/health")
async def health_check():
    return APIResponse(data={"status": "ok", "app": settings.APP_NAME, "version": "0.1.0"})


# ---- OpenAPI BearerAuth（仅声明方案，不强制全局认证） ----
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(title=settings.APP_NAME, version="0.1.0", routes=app.routes)
    schema.setdefault("components", {})["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "description": "先执行 POST /api/auth/login 获取 Token，然后粘贴到此处",
        }
    }
    # 全局关联 BearerAuth → Swagger 请求时自动带 Token
    # 注意：这只影响 Swagger UI 的发请求行为，不改变服务端鉴权
    schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi
