from psycopg import AsyncConnection


async def get_cart_by_user(db: AsyncConnection, user_id: int) -> dict | None:
    query = """
        SELECT id, user_id, updated_at
        FROM carts
        WHERE user_id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))
        return await cur.fetchone()


async def get_or_create_cart(db: AsyncConnection, user_id: int) -> dict:
    query = """
        INSERT INTO carts (user_id)
        VALUES (%s)
        ON CONFLICT (user_id)
        DO UPDATE SET updated_at = CURRENT_TIMESTAMP
        RETURNING id, user_id, updated_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))
        return await cur.fetchone()


async def get_cart_items(
    db: AsyncConnection, cart_id: int, only_active: bool = False
) -> list[dict]:
    extra_filter = "AND ci.is_saved_for_later = FALSE" if only_active else ""
    query = f"""
        SELECT
            ci.id,
            ci.product_id,
            p.booth_id,
            p.title,
            p.price,
            p.stock,
            ci.quantity,
            (p.price * ci.quantity) AS subtotal,
            ci.is_saved_for_later,
            ci.created_at
        FROM cart_items ci
        INNER JOIN products p ON p.id = ci.product_id
        WHERE ci.cart_id = %s {extra_filter}
        ORDER BY ci.created_at DESC, ci.id DESC
    """
    async with db.cursor() as cur:
        await cur.execute(query, (cart_id,))
        return await cur.fetchall()


async def get_cart_item(
    db: AsyncConnection, cart_id: int, product_id: int
) -> dict | None:
    query = """
        SELECT id, cart_id, product_id, quantity, is_saved_for_later
        FROM cart_items
        WHERE cart_id = %s AND product_id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (cart_id, product_id))
        return await cur.fetchone()


async def get_cart_item_detail(
    db: AsyncConnection, cart_id: int, product_id: int
) -> dict | None:
    query = """
        SELECT
            ci.id,
            ci.product_id,
            p.booth_id,
            p.title,
            p.price,
            p.stock,
            ci.quantity,
            (p.price * ci.quantity) AS subtotal,
            ci.is_saved_for_later,
            ci.created_at
        FROM cart_items ci
        INNER JOIN products p ON p.id = ci.product_id
        WHERE ci.cart_id = %s AND ci.product_id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (cart_id, product_id))
        return await cur.fetchone()


async def upsert_cart_item(
    db: AsyncConnection,
    cart_id: int,
    product_id: int,
    quantity: int,
    is_saved_for_later: bool,
) -> dict:
    query = """
        INSERT INTO cart_items (cart_id, product_id, quantity, is_saved_for_later)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (cart_id, product_id)
        DO UPDATE SET
            quantity = EXCLUDED.quantity,
            is_saved_for_later = EXCLUDED.is_saved_for_later
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (cart_id, product_id, quantity, is_saved_for_later))
        await cur.fetchone()
    return await get_cart_item_detail(db, cart_id, product_id)


async def update_cart_item(
    db: AsyncConnection,
    cart_id: int,
    product_id: int,
    quantity: int | None,
    is_saved_for_later: bool | None,
) -> dict | None:
    query = """
        UPDATE cart_items
        SET
            quantity = COALESCE(%s, quantity),
            is_saved_for_later = COALESCE(%s, is_saved_for_later)
        WHERE cart_id = %s AND product_id = %s
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (quantity, is_saved_for_later, cart_id, product_id))
        row = await cur.fetchone()
        if not row:
            return None
    return await get_cart_item_detail(db, cart_id, product_id)


async def delete_cart_item(
    db: AsyncConnection, cart_id: int, product_id: int
) -> bool:
    query = """
        DELETE FROM cart_items
        WHERE cart_id = %s AND product_id = %s
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (cart_id, product_id))
        row = await cur.fetchone()
        return row is not None


async def clear_cart(
    db: AsyncConnection, cart_id: int, only_active: bool = False
) -> None:
    if only_active:
        query = "DELETE FROM cart_items WHERE cart_id = %s AND is_saved_for_later = FALSE"
    else:
        query = "DELETE FROM cart_items WHERE cart_id = %s"
    async with db.cursor() as cur:
        await cur.execute(query, (cart_id,))
