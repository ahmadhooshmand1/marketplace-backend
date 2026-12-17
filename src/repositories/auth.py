import uuid
from datetime import datetime

from psycopg import AsyncConnection


async def create_refresh_token(
    db: AsyncConnection,
    user_id: int,
    token_hash: str,
    family_id: uuid.UUID,
    expires_at: datetime,
) -> dict:
    query = """
        INSERT INTO refresh_tokens (user_id, token_hash, family_id, expires_at)
        VALUES (%s, %s, %s, %s)
        RETURNING id, user_id, family_id, expires_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id, token_hash, family_id, expires_at))
        return await cur.fetchone()


async def get_refresh_token_for_update(
    db: AsyncConnection, token_hash: str
) -> dict | None:
    query = """
        SELECT id, user_id, family_id, expires_at, revoked_at
        FROM refresh_tokens
        WHERE token_hash = %s
        FOR UPDATE
    """
    async with db.cursor() as cur:
        await cur.execute(query, (token_hash,))
        return await cur.fetchone()


async def revoke_token_by_id(db: AsyncConnection, token_id: int) -> None:
    query = """
        UPDATE refresh_tokens
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE id = %s AND revoked_at IS NULL
    """
    async with db.cursor() as cur:
        await cur.execute(query, (token_id,))


async def revoke_token_by_hash(db: AsyncConnection, token_hash: str) -> bool:
    query = """
        UPDATE refresh_tokens
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE token_hash = %s AND revoked_at IS NULL
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (token_hash,))
        row = await cur.fetchone()
        return row is not None


async def revoke_token_family(db: AsyncConnection, family_id: uuid.UUID) -> None:
    query = """
        UPDATE refresh_tokens
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE family_id = %s AND revoked_at IS NULL
    """
    async with db.cursor() as cur:
        await cur.execute(query, (family_id,))