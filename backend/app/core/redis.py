"""
Redis 连接管理
"""
import redis.asyncio as aioredis

from app.core.config import settings

# 全局 Redis 连接池
_redis_pool: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """获取 Redis 连接（连接池懒加载）"""
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True,
            protocol=2,                # 兼容旧版 Redis (< 6.0)
            socket_connect_timeout=3,
            health_check_interval=0,   # 禁用健康检查避免后台连接
        )
    return _redis_pool


async def close_redis():
    """关闭 Redis 连接"""
    global _redis_pool
    if _redis_pool:
        await _redis_pool.close()
        _redis_pool = None
