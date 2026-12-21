from psycopg import AsyncConnection


async def ensure_wallet(db: AsyncConnection, user_id: int) -> None:
    query = """
        INSERT INTO wallets (user_id, balance)
        VALUES (%s, 0)
        ON CONFLICT (user_id) DO NOTHING
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))


async def get_wallet_by_user(
    db: AsyncConnection, user_id: int, for_update: bool = False
) -> dict | None:
    lock = " FOR UPDATE" if for_update else ""
    query = f"""
        SELECT id, user_id, balance, updated_at
        FROM wallets
        WHERE user_id = %s{lock}
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))
        return await cur.fetchone()


async def adjust_wallet_balance(
    db: AsyncConnection, wallet_id: int, delta: int
) -> dict:
    query = """
        UPDATE wallets
        SET balance = balance + %s, updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
        RETURNING id, user_id, balance, updated_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (delta, wallet_id))
        return await cur.fetchone()


async def insert_transaction_idempotent(
    db: AsyncConnection,
    wallet_id: int,
    amount: int,
    transaction_type: str,
    idempotency_key: str,
) -> dict | None:
    query = """
        INSERT INTO wallet_transactions (wallet_id, amount, transaction_type, idempotency_key)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (idempotency_key) DO NOTHING
        RETURNING id, wallet_id, amount, transaction_type, idempotency_key, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query, (wallet_id, amount, transaction_type, idempotency_key)
        )
        return await cur.fetchone()


async def get_transaction_by_idempotency_key(
    db: AsyncConnection, idempotency_key: str
) -> dict | None:
    query = """
        SELECT id, wallet_id, amount, transaction_type, idempotency_key, created_at
        FROM wallet_transactions
        WHERE idempotency_key = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (idempotency_key,))
        return await cur.fetchone()


async def list_transactions(
    db: AsyncConnection, wallet_id: int, limit: int, offset: int
) -> list[dict]:
    query = """
        SELECT id, wallet_id, amount, transaction_type, idempotency_key, created_at
        FROM wallet_transactions
        WHERE wallet_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s OFFSET %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (wallet_id, limit, offset))
        return await cur.fetchall()
