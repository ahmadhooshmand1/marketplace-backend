from psycopg import AsyncConnection


async def create_coupon(
    db: AsyncConnection,
    booth_id: int | None,
    code: str,
    discount_amount: int,
    min_order_amount: int,
) -> dict:
    query = """
        INSERT INTO coupons (booth_id, code, discount_amount, min_order_amount)
        VALUES (%s, %s, %s, %s)
        RETURNING id, booth_id, code, discount_amount, min_order_amount, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query, (booth_id, code, discount_amount, min_order_amount)
        )
        return await cur.fetchone()


async def get_coupon_by_code(db: AsyncConnection, code: str) -> dict | None:
    query = """
        SELECT id, booth_id, code, discount_amount, min_order_amount, created_at
        FROM coupons
        WHERE code = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (code,))
        return await cur.fetchone()


async def get_coupon_by_id(db: AsyncConnection, coupon_id: int) -> dict | None:
    query = """
        SELECT id, booth_id, code, discount_amount, min_order_amount, created_at
        FROM coupons
        WHERE id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (coupon_id,))
        return await cur.fetchone()


async def list_coupons_by_booth(db: AsyncConnection, booth_id: int) -> list[dict]:
    query = """
        SELECT id, booth_id, code, discount_amount, min_order_amount, created_at
        FROM coupons
        WHERE booth_id = %s
        ORDER BY created_at DESC, id DESC
    """
    async with db.cursor() as cur:
        await cur.execute(query, (booth_id,))
        return await cur.fetchall()


async def delete_coupon(
    db: AsyncConnection, coupon_id: int, booth_id: int
) -> bool:
    query = """
        DELETE FROM coupons
        WHERE id = %s AND booth_id = %s
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (coupon_id, booth_id))
        row = await cur.fetchone()
        return row is not None
