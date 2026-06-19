"""认证业务逻辑"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateEntry, InvalidCredentials
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User


async def register(db: AsyncSession, username: str, email: str, password: str) -> dict:
    """用户注册，成功返回 user_id + username"""
    result = await db.execute(
        select(User).where((User.username == username) | (User.email == email))
    )
    existing = result.scalar_one_or_none()
    if existing:
        if existing.username == username:
            raise DuplicateEntry("用户名已被注册")
        raise DuplicateEntry("邮箱已被注册")

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()
    return {"user_id": user.id, "username": user.username}


async def login(db: AsyncSession, username: str, password: str) -> dict:
    """用户登录，成功返回 JWT token + user 信息"""
    result = await db.execute(
        select(User).where((User.username == username) | (User.email == username))
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        raise InvalidCredentials()
    if user.status != 1:
        raise InvalidCredentials("账户已被禁用或注销")

    token = create_access_token(user.id)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 86400,  # 24h (开发期长一点)
        "user": {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "avatar_url": user.avatar_url,
        },
    }
