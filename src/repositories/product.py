from psycopg import Connection


def create_product(
    db: Connection,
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
    return db.execute(
        query,
        (title, description, price, stock, lead_time_days, booth_id, user_id),
    ).fetchone()


def list_products(
    db: Connection,
    booth_id: int | None,
    min_price: int | None,
    max_price: int | None,
    limit: int,
    offset: int,
) -> list[dict]:
    query = """
        SELECT
            id, booth_id, title, description,
            price, stock, lead_time_days, created_at
        FROM products
        WHERE (%s::bigint IS NULL OR booth_id = %s)
          AND (%s::bigint IS NULL OR price >= %s)
          AND (%s::bigint IS NULL OR price <= %s)
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
    """
    return db.execute(
        query,
        (booth_id, booth_id, min_price, min_price, max_price, max_price, limit, offset),
    ).fetchall()


def get_product_by_id(db: Connection, product_id: int) -> dict | None:
    query = """
        SELECT
            id, booth_id, title, description,
            price, stock, lead_time_days, created_at
        FROM products
        WHERE id = %s
    """
    return db.execute(query, (product_id,)).fetchone()


def get_product_owner(db: Connection, product_id: int) -> dict | None:
    query = """
        SELECT p.id, b.user_id AS owner_id
        FROM products p
        JOIN booths b ON p.booth_id = b.id
        WHERE p.id = %s
    """
    return db.execute(query, (product_id,)).fetchone()


def update_product(
    db: Connection,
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
    return db.execute(
        query,
        (title, description, price, stock, lead_time_days, product_id, user_id),
    ).fetchone()


def delete_product(db: Connection, product_id: int, user_id: int) -> dict | None:
    query = """
        DELETE FROM products p
        USING booths b
        WHERE p.id = %s AND p.booth_id = b.id AND b.user_id = %s
        RETURNING p.id
    """
    return db.execute(query, (product_id, user_id)).fetchone()