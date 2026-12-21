from psycopg import AsyncConnection

ALLOWED_SORTS = {
    "newest": "p.created_at DESC, p.id DESC",
    "price_asc": "p.price ASC, p.id DESC",
    "price_desc": "p.price DESC, p.id DESC",
    "best_selling": "COALESCE(s.sales_count, 0) DESC, p.created_at DESC, p.id DESC",
    "top_rated": "COALESCE(r.avg_rating, 0) DESC, p.created_at DESC, p.id DESC",
}


async def create_product(
    db: AsyncConnection,
    booth_id: int,
    title: str,
    description: str | None,
    price: int,
    stock: int,
    lead_time_days: int,
) -> dict:
    query = """
        INSERT INTO products (booth_id, title, description, price, stock, lead_time_days)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id, booth_id, title, description, price, stock, lead_time_days, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query, (booth_id, title, description, price, stock, lead_time_days)
        )
        return await cur.fetchone()


async def get_product_by_id(db: AsyncConnection, product_id: int) -> dict | None:
    query = """
        SELECT id, booth_id, title, description, price, stock, lead_time_days, created_at
        FROM products
        WHERE id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id,))
        return await cur.fetchone()


async def get_product_with_owner(
    db: AsyncConnection, product_id: int
) -> dict | None:
    query = """
        SELECT
            p.id,
            p.booth_id,
            p.title,
            p.description,
            p.price,
            p.stock,
            p.lead_time_days,
            p.created_at,
            b.user_id AS owner_id
        FROM products p
        INNER JOIN booths b ON b.id = p.booth_id
        WHERE p.id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id,))
        return await cur.fetchone()


async def list_products(
    db: AsyncConnection,
    booth_id: int | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    limit: int = 20,
    offset: int = 0,
    city: str | None = None,
    min_rating: float | None = None,
    q: str | None = None,
    sort_by: str = "newest",
) -> list[dict]:
    order_clause = ALLOWED_SORTS.get(sort_by, ALLOWED_SORTS["newest"])

    select_cols = [
        "p.id",
        "p.booth_id",
        "p.title",
        "p.description",
        "p.price",
        "p.stock",
        "p.lead_time_days",
        "p.created_at",
    ]
    joins: list[str] = []
    conditions: list[str] = []
    join_params: list = []
    where_params: list = []

    if city is not None:
        select_cols.append("b.city AS booth_city")
        joins.append("INNER JOIN booths b ON b.id = p.booth_id")
        conditions.append("b.city = %s")
        where_params.append(city)

    if min_rating is not None:
        select_cols.append("ROUND(r.avg_rating::numeric, 2)::float AS avg_rating")
        joins.append(
            """
            INNER JOIN (
                SELECT product_id, AVG(rating)::float AS avg_rating
                FROM product_reviews
                GROUP BY product_id
                HAVING AVG(rating) >= %s
            ) r ON r.product_id = p.id
            """
        )
        join_params.append(min_rating)
    elif sort_by == "top_rated":
        select_cols.append("ROUND(COALESCE(r.avg_rating, 0)::numeric, 2)::float AS avg_rating")
        joins.append(
            """
            LEFT JOIN (
                SELECT product_id, AVG(rating)::float AS avg_rating
                FROM product_reviews
                GROUP BY product_id
            ) r ON r.product_id = p.id
            """
        )

    if sort_by == "best_selling":
        select_cols.append("COALESCE(s.sales_count, 0)::int AS sales_count")
        joins.append(
            """
            LEFT JOIN (
                SELECT product_id, SUM(quantity)::int AS sales_count
                FROM order_items
                GROUP BY product_id
            ) s ON s.product_id = p.id
            """
        )

    if booth_id is not None:
        conditions.append("p.booth_id = %s")
        where_params.append(booth_id)
    if min_price is not None:
        conditions.append("p.price >= %s")
        where_params.append(min_price)
    if max_price is not None:
        conditions.append("p.price <= %s")
        where_params.append(max_price)
    if q is not None and q.strip():
        conditions.append("p.title ILIKE %s")
        where_params.append(f"%{q.strip()}%")

    join_sql = "\n".join(joins)
    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    query = f"""
        SELECT {", ".join(select_cols)}
        FROM products p
        {join_sql}
        {where_sql}
        ORDER BY {order_clause}
        LIMIT %s OFFSET %s
    """
    params = [*join_params, *where_params, limit, offset]
    async with db.cursor() as cur:
        await cur.execute(query, params)
        return await cur.fetchall()


async def update_product(
    db: AsyncConnection,
    product_id: int,
    title: str | None,
    description: str | None,
    price: int | None,
    stock: int | None,
    lead_time_days: int | None,
) -> dict | None:
    query = """
        UPDATE products
        SET
            title = COALESCE(%s, title),
            description = COALESCE(%s, description),
            price = COALESCE(%s, price),
            stock = COALESCE(%s, stock),
            lead_time_days = COALESCE(%s, lead_time_days)
        WHERE id = %s
        RETURNING id, booth_id, title, description, price, stock, lead_time_days, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query,
            (title, description, price, stock, lead_time_days, product_id),
        )
        return await cur.fetchone()


async def delete_product(db: AsyncConnection, product_id: int) -> bool:
    query = """
        DELETE FROM products
        WHERE id = %s
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_id,))
        row = await cur.fetchone()
        return row is not None
