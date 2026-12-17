from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from src.config import settings

pool = AsyncConnectionPool(
    conninfo=settings.database_url,
    min_size=5,
    max_size=30,
    timeout=10.0,
    open=False,
    kwargs={"row_factory": dict_row},
)


async def open_db_pool() -> None:
    await pool.open()


async def close_db_pool() -> None:
    await pool.close()