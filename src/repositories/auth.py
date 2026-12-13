import uuid
from datetime import datetime

from psycopg import Connection


def create_refresh_token(
    db: Connection,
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
    return db.execute(query, (user_id, token_hash, family_id, expires_at)).fetchone()


def get_refresh_token_for_update(db: Connection, token_hash: str) -> dict | None:
    query = """
        SELECT id, user_id, family_id, expires_at, revoked_at
        FROM refresh_tokens
        WHERE token_hash = %s
        FOR UPDATE
    """
    return db.execute(query, (token_hash,)).fetchone()


def revoke_token_by_id(db: Connection, token_id: int) -> None:
    query = """
        UPDATE refresh_tokens
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE id = %s AND revoked_at IS NULL
    """
    db.execute(query, (token_id,))


def revoke_token_by_hash(db: Connection, token_hash: str) -> bool:
    query = """
        UPDATE refresh_tokens
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE token_hash = %s AND revoked_at IS NULL
        RETURNING id
    """
    return db.execute(query, (token_hash,)).fetchone() is not None


def revoke_token_family(db: Connection, family_id: uuid.UUID) -> None:
    query = """
        UPDATE refresh_tokens
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE family_id = %s AND revoked_at IS NULL
    """
    db.execute(query, (family_id,))