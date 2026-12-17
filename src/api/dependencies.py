from collections.abc import AsyncGenerator

from psycopg import AsyncConnection

from src.connections.postgresql import pool


async def get_db() -> AsyncGenerator[AsyncConnection, None]:
    async with pool.connection() as conn:
        yield conn