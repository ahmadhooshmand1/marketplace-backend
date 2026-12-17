from psycopg import AsyncConnection


async def create_booth(
    db: AsyncConnection,
    user_id: int,
    name: str,
    slug: str,
    city: str,
    description: str | None,
) -> dict:
    query = """
        INSERT INTO booths (user_id, name, slug, city, description)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, user_id, name, slug, city, description, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id, name, slug, city, description))
        return await cur.fetchone()


async def list_booths(
    db: AsyncConnection, city: str | None, limit: int, offset: int
) -> list[dict]:
    conditions = []
    params: list[object] = []

    if city is not None:
        conditions.append("city = %s")
        params.append(city)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    params.extend([limit, offset])

    query = f"""
        SELECT id, user_id, name, slug, city, description, created_at
        FROM booths
        {where_clause}
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, params)
        return await cur.fetchall()


async def get_booths_by_user(db: AsyncConnection, user_id: int) -> list[dict]:
    query = """
        SELECT id, user_id, name, slug, city, description, created_at
        FROM booths
        WHERE user_id = %s
        ORDER BY created_at DESC
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))
        return await cur.fetchall()


async def get_booth_by_id(db: AsyncConnection, booth_id: int) -> dict | None:
    query = """
        SELECT id, user_id, name, slug, city, description, created_at
        FROM booths
        WHERE id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (booth_id,))
        return await cur.fetchone()


async def update_booth(
    db: AsyncConnection,
    user_id: int,
    name: str | None,
    city: str | None,
    description: str | None,
) -> dict | None:
    query = """
        UPDATE booths
        SET
            name = COALESCE(%s, name),
            city = COALESCE(%s, city),
            description = COALESCE(%s, description)
        WHERE user_id = %s
        RETURNING id, user_id, name, slug, city, description, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (name, city, description, user_id))
        return await cur.fetchone()


async def delete_booth(
    db: AsyncConnection, booth_id: int, user_id: int
) -> dict | None:
    query = """
        DELETE FROM booths
        WHERE id = %s AND user_id = %s
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (booth_id, user_id))
        return await cur.fetchone()


async def get_booth_by_slug(db: AsyncConnection, slug: str) -> dict | None:
    query = """
        SELECT
            b.id,
            b.user_id,
            b.name,
            b.slug,
            b.city,
            b.description,
            b.created_at,
            COUNT(DISTINCT p.id) AS products_count,
            COALESCE(ROUND(AVG(r.rating)::numeric, 2), 0)::float AS average_rating,
            COUNT(r.id) AS reviews_count
        FROM booths b
        LEFT JOIN products p ON p.booth_id = b.id
        LEFT JOIN product_reviews r ON r.product_id = p.id
        WHERE b.slug = %s
        GROUP BY b.id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (slug,))
        return await cur.fetchone()