from psycopg import Connection


def create_review(
    db: Connection,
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
    return db.execute(query, (user_id, product_id, rating, comment)).fetchone()


def list_product_reviews(
    db: Connection, product_id: int, limit: int, offset: int
) -> list[dict]:
    query = """
        SELECT id, user_id, product_id, rating, comment, created_at
        FROM product_reviews
        WHERE product_id = %s
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
    """
    return db.execute(query, (product_id, limit, offset)).fetchall()