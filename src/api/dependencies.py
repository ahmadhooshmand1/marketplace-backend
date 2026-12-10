from collections.abc import Generator

import psycopg

from src.connections.postgresql import pool


def get_db() -> Generator[psycopg.Connection, None, None]:
    with pool.connection() as conn:
        yield conn