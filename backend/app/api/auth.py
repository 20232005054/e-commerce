"""认证路由：注册 / 登录 / 登出"""
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_token
from app.core.redis import get_redis
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.common import APIResponse
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register")
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    result = await auth_service.register(db, req.username, req.email, req.password)
    return APIResponse(data=result)


@router.post("/login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录，返回 JWT Token"""
    result = await auth_service.login(db, req.username, req.password)
    return APIResponse(data=result)


@router.post("/logout")
async def logout(token: str = Depends(get_token)):
    """登出：Token 加入 Redis 黑名单（有效期同 JWT）"""
    from app.core.security import decode_access_token
    try:
        payload = decode_access_token(token)
        exp = payload.get("exp", 0)
        import time
        ttl = max(int(exp - time.time()), 1)
    except Exception:
        ttl = 86400

    r = await get_redis()
    await r.setex(f"blacklist:{token}", ttl, "1")
    return APIResponse(message="已登出")
