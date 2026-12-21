import json

from fastapi import HTTPException, status
from psycopg import AsyncConnection

from src.config import settings
from src.connections.redis import cache_delete, cache_get, cache_set
from src.repositories import analytics as analytics_repo
from src.repositories import booth as booth_repo

PLATFORM_STATS_KEY = "analytics:platform_stats"


def booth_sales_cache_key(booth_id: int) -> str:
    return f"analytics:booth_sales:{booth_id}"


async def invalidate_booth_sales_cache(booth_ids: set[int] | list[int]) -> None:
    keys = [booth_sales_cache_key(bid) for bid in booth_ids]
    await cache_delete(*keys)


async def get_my_booth_sales_stats(db: AsyncConnection, user_id: int) -> dict:
    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )

    booth_id = booths[0]["id"]
    key = booth_sales_cache_key(booth_id)

    cached = await cache_get(key)
    if cached is not None:
        data = json.loads(cached)
        data["cache_hit"] = True
        data["cache_strategy"] = "invalidate_on_write"
        return data

    data = await analytics_repo.get_booth_sales_stats(db, booth_id)
    await cache_set(key, json.dumps(data, ensure_ascii=False), ttl=None)
    data["cache_hit"] = False
    data["cache_strategy"] = "invalidate_on_write"
    return data


async def get_platform_stats(db: AsyncConnection) -> dict:
    cached = await cache_get(PLATFORM_STATS_KEY)
    if cached is not None:
        data = json.loads(cached)
        data["cache_hit"] = True
        data["cache_strategy"] = f"ttl_{settings.platform_cache_ttl_seconds}s"
        return data

    data = await analytics_repo.get_platform_stats(db)
    await cache_set(
        PLATFORM_STATS_KEY,
        json.dumps(data, ensure_ascii=False),
        ttl=settings.platform_cache_ttl_seconds,
    )
    data["cache_hit"] = False
    data["cache_strategy"] = f"ttl_{settings.platform_cache_ttl_seconds}s"
    return data
