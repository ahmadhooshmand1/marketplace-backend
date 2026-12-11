from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from src.config import settings

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=10,
    open=False,
    check=ConnectionPool.check_connection,
    kwargs={"row_factory": dict_row},
)


def open_db_pool() -> None:
    pool.open()


def close_db_pool() -> None:
    pool.close()