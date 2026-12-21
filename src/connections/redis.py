import redis.asyncio as aioredis

from src.config import settings

redis_client: aioredis.Redis | None = None


async def open_redis() -> None:
    global redis_client
    redis_client = aioredis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
    )


async def close_redis() -> None:
    global redis_client
    if redis_client is not None:
        await redis_client.aclose()
        redis_client = None


async def cache_get(key: str) -> str | None:
    if not settings.cache_enabled or redis_client is None:
        return None
    try:
        return await redis_client.get(key)
    except Exception:
        return None


async def cache_set(key: str, value: str, ttl: int | None = None) -> None:
    if not settings.cache_enabled or redis_client is None:
        return
    try:
        if ttl is not None:
            await redis_client.set(key, value, ex=ttl)
        else:
            await redis_client.set(key, value)
    except Exception:
        return


async def cache_delete(*keys: str) -> None:
    if not keys or redis_client is None:
        return
    try:
        await redis_client.delete(*keys)
    except Exception:
        return


async def redis_ping() -> bool:
    if redis_client is None:
        return False
    try:
        return bool(await redis_client.ping())
    except Exception:
        return False
