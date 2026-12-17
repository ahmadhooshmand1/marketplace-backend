from psycopg import AsyncConnection


async def create_product(
    db: AsyncConnection,
    user_id: int,
    booth_id: int,
    title: str,
    description: str | None,
    price: int,
    stock: int,
    lead_time_days: int,
) -> dict | None:
    query = """
        INSERT INTO products (
            booth_id, title, description, price, stock, lead_time_days
        )
        SELECT b.id, %s, %s, %s, %s, %s
        FROM booths b
        WHERE b.id = %s AND b.user_id = %s
        RETURNING
            id, booth_id, title, description,
            price, stock, lead_time_days, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query,
            (title, description, price, stock, lead_time_days, booth_id, user_id),
        )
        return await cur.fetchone()


async def list_products(
    db: AsyncConnection,
    booth_id: int | None,
    min_price: int | None,
    max_price: int | None,
    limit: int,
    offset: int,
) -> list[dict]:
    conditions = []
    params: list[object] = []

    if booth_id is not None:
        conditions.append("booth_id = %s")
        params.append(booth_id)
    if min_price is not None:
        conditions.append("price >= %s")
        params.append(min_price)
    if max_price is not None:
        conditions.append("price <= %s")
        params.append(max_price)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    params.extend([limit, offset])

    query = f"""
        SELECT
            id, booth_id, title, description,
            price, stock, lead_time_days, created_at
        FROM products
        {where_clause}
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, params)
        return await cur.fetchall()


async def get_product_by_id(db: AsyncConnection, product_id: int) -> dict | None:
    query = """
        SELECT
            id, booth_id, title, description,
            price, stock, lead_time_days, created_at
        FROM products
        WHERE id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id,))
        return await cur.fetchone()


async def get_product_owner(db: AsyncConnection, product_id: int) -> dict | None:
    query = """
        SELECT p.id, b.user_id AS owner_id
        FROM products p
        JOIN booths b ON p.booth_id = b.id
        WHERE p.id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id,))
        return await cur.fetchone()


async def update_product(
    db: AsyncConnection,
    product_id: int,
    user_id: int,
    title: str | None,
    description: str | None,
    price: int | None,
    stock: int | None,
    lead_time_days: int | None,
) -> dict | None:
    query = """
        UPDATE products p
        SET
            title = COALESCE(%s, p.title),
            description = COALESCE(%s, p.description),
            price = COALESCE(%s, p.price),
            stock = COALESCE(%s, p.stock),
            lead_time_days = COALESCE(%s, p.lead_time_days)
        FROM booths b
        WHERE p.id = %s AND p.booth_id = b.id AND b.user_id = %s
        RETURNING
            p.id, p.booth_id, p.title, p.description,
            p.price, p.stock, p.lead_time_days, p.created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query,
            (title, description, price, stock, lead_time_days, product_id, user_id),
        )
        return await cur.fetchone()


async def delete_product(
    db: AsyncConnection, product_id: int, user_id: int
) -> dict | None:
    query = """
        DELETE FROM products p
        USING booths b
        WHERE p.id = %s AND p.booth_id = b.id AND b.user_id = %s
        RETURNING p.id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id, user_id))
        return await cur.fetchone()