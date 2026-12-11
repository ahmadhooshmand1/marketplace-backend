from psycopg import Connection


def create_booth(
    db: Connection,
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
    return db.execute(query, (user_id, name, slug, city, description)).fetchone()


def list_booths(
    db: Connection, city: str | None, limit: int, offset: int
) -> list[dict]:
    query = """
        SELECT id, user_id, name, slug, city, description, created_at
        FROM booths
        WHERE (%s::text IS NULL OR city = %s)
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
    """
    return db.execute(query, (city, city, limit, offset)).fetchall()


def get_booths_by_user(db: Connection, user_id: int) -> list[dict]:
    query = """
        SELECT id, user_id, name, slug, city, description, created_at
        FROM booths
        WHERE user_id = %s
        ORDER BY created_at DESC
    """
    return db.execute(query, (user_id,)).fetchall()


def get_booth_by_id(db: Connection, booth_id: int) -> dict | None:
    query = """
        SELECT id, user_id, name, slug, city, description, created_at
        FROM booths
        WHERE id = %s
    """
    return db.execute(query, (booth_id,)).fetchone()


def update_booth(
    db: Connection,
    booth_id: int,
    user_id: int,
    name: str | None,
    slug: str | None,
    city: str | None,
    description: str | None,
) -> dict | None:
    query = """
        UPDATE booths
        SET
            name = COALESCE(%s, name),
            slug = COALESCE(%s, slug),
            city = COALESCE(%s, city),
            description = COALESCE(%s, description)
        WHERE id = %s AND user_id = %s
        RETURNING id, user_id, name, slug, city, description, created_at
    """
    return db.execute(
        query,
        (name, slug, city, description, booth_id, user_id),
    ).fetchone()


def delete_booth(db: Connection, booth_id: int, user_id: int) -> dict | None:
    query = """
        DELETE FROM booths
        WHERE id = %s AND user_id = %s
        RETURNING id
    """
    return db.execute(query, (booth_id, user_id)).fetchone()