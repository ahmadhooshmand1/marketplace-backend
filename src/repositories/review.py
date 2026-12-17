from psycopg import AsyncConnection


async def create_review(
    db: AsyncConnection,
    user_id: int,
    product_id: int,
    rating: int,
    comment: str | None,
) -> dict:
    query = """
        INSERT INTO product_reviews (user_id, product_id, rating, comment)
        VALUES (%s, %s, %s, %s)
        RETURNING id, user_id, product_id, rating, comment, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id, product_id, rating, comment))
        return await cur.fetchone()


async def list_product_reviews(
    db: AsyncConnection, product_id: int, limit: int, offset: int
) -> list[dict]:
    query = """
        SELECT id, user_id, product_id, rating, comment, created_at
        FROM product_reviews
        WHERE product_id = %s
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id, limit, offset))
        return await cur.fetchall()