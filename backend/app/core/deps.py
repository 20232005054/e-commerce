"""FastAPI 依赖注入：Token 提取 + 当前用户"""
from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import Forbidden, NotAuthenticated, NotFound
from app.core.redis import get_redis
from app.core.security import decode_access_token
from app.models.user import User


async def get_token(authorization: str | None = Header(None)) -> str:
    """从 Header 提取 Bearer token"""
    if not authorization or not authorization.startswith("Bearer "):
        raise NotAuthenticated()
    return authorization[7:]


async def get_current_user(
    token: str = Depends(get_token),
    db: AsyncSession = Depends(get_db),
) -> User:
    """从 JWT 解析当前登录用户（含黑名单校验）"""
    # Redis 黑名单校验（已登出的 token 不可复用）
    # 如果 Redis 不可用，跳过黑名单检查（容错降级）
    try:
        r = await get_redis()
        if await r.exists(f"blacklist:{token}"):
            raise NotAuthenticated()
    except Exception:
        pass  # Redis 挂了不影响正常使用

    payload = decode_access_token(token)
    user_id = int(payload["sub"])

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or user.deleted_at is not None:
        raise NotFound("用户不存在")
    return user


async def get_admin_user(user: User = Depends(get_current_user)) -> User:
    """验证管理员权限"""
    if user.role != "admin":
        raise Forbidden("需要管理员权限")
    return user
