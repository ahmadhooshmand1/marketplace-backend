from psycopg import AsyncConnection


async def address_belongs_to_user(
    db: AsyncConnection, address_id: int, user_id: int
) -> bool:
    query = """
        SELECT 1
        FROM user_addresses
        WHERE id = %s AND user_id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (address_id, user_id))
        return await cur.fetchone() is not None


async def lock_products_for_order(
    db: AsyncConnection, product_ids: list[int]
) -> list[dict]:
    query = """
        SELECT id, booth_id, title, price, stock
        FROM products
        WHERE id = ANY(%s)
        ORDER BY id ASC
        FOR UPDATE
    """
    async with db.cursor() as cur:
        await cur.execute(query, (product_ids,))
        return await cur.fetchall()


async def decrement_product_stock(
    db: AsyncConnection, product_id: int, quantity: int
) -> None:
    query = """
        UPDATE products
        SET stock = stock - %s
        WHERE id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (quantity, product_id))


async def create_order(
    db: AsyncConnection,
    user_id: int,
    address_id: int,
    items_total: int,
    discount_amount: int,
    shipping_fee: int,
    service_fee: int,
    final_amount: int,
    payment_method: str,
    order_status: str,
) -> dict:
    query = """
        INSERT INTO orders (
            user_id,
            address_id,
            items_total,
            discount_amount,
            shipping_fee,
            service_fee,
            final_amount,
            payment_method,
            status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING
            id,
            user_id,
            address_id,
            items_total,
            discount_amount,
            shipping_fee,
            service_fee,
            final_amount,
            payment_method,
            status,
            created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query,
            (
                user_id,
                address_id,
                items_total,
                discount_amount,
                shipping_fee,
                service_fee,
                final_amount,
                payment_method,
                order_status,
            ),
        )
        return await cur.fetchone()


async def create_order_item(
    db: AsyncConnection,
    order_id: int,
    product_id: int,
    quantity: int,
    price_at_purchase: int,
) -> dict:
    query = """
        INSERT INTO order_items (order_id, product_id, quantity, price_at_purchase)
        VALUES (%s, %s, %s, %s)
        RETURNING id, order_id, product_id, quantity, price_at_purchase
    """
    async with db.cursor() as cur:
        await cur.execute(query, (order_id, product_id, quantity, price_at_purchase))
        return await cur.fetchone()


async def get_order_by_id(db: AsyncConnection, order_id: int) -> dict | None:
    query = """
        SELECT
            id,
            user_id,
            address_id,
            items_total,
            discount_amount,
            shipping_fee,
            service_fee,
            final_amount,
            payment_method,
            status,
            created_at
        FROM orders
        WHERE id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (order_id,))
        return await cur.fetchone()


async def get_order_items_by_order_ids(
    db: AsyncConnection, order_ids: list[int]
) -> list[dict]:
    if not order_ids:
        return []
    query = """
        SELECT
            oi.id,
            oi.order_id,
            oi.product_id,
            p.booth_id,
            p.title,
            oi.quantity,
            oi.price_at_purchase
        FROM order_items oi
        INNER JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = ANY(%s)
        ORDER BY oi.id ASC
    """
    async with db.cursor() as cur:
        await cur.execute(query, (order_ids,))
        return await cur.fetchall()


async def list_orders_by_user(
    db: AsyncConnection,
    user_id: int,
    limit: int,
    offset: int,
    q: str | None = None,
) -> list[dict]:
    params: list = [user_id]
    search_clause = ""
    if q is not None and q.strip():
        search_clause = """
            AND EXISTS (
                SELECT 1
                FROM order_items oi
                INNER JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = o.id AND p.title ILIKE %s
            )
        """
        params.append(f"%{q.strip()}%")

    params.extend([limit, offset])
    query = f"""
        SELECT
            o.id,
            o.user_id,
            o.address_id,
            o.items_total,
            o.discount_amount,
            o.shipping_fee,
            o.service_fee,
            o.final_amount,
            o.payment_method,
            o.status,
            o.created_at
        FROM orders o
        WHERE o.user_id = %s
        {search_clause}
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT %s OFFSET %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, params)
        return await cur.fetchall()


async def list_orders_by_booth(
    db: AsyncConnection,
    booth_id: int,
    limit: int,
    offset: int,
    q: str | None = None,
) -> list[dict]:
    params: list = [booth_id]
    extra_filter = ""
    if q is not None and q.strip():
        extra_filter = "AND p.title ILIKE %s"
        params.append(f"%{q.strip()}%")

    params.extend([limit, offset])
    query = f"""
        SELECT DISTINCT
            o.id,
            o.user_id,
            o.address_id,
            o.items_total,
            o.discount_amount,
            o.shipping_fee,
            o.service_fee,
            o.final_amount,
            o.payment_method,
            o.status,
            o.created_at
        FROM orders o
        INNER JOIN order_items oi ON oi.order_id = o.id
        INNER JOIN products p ON p.id = oi.product_id
        WHERE p.booth_id = %s {extra_filter}
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT %s OFFSET %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, params)
        return await cur.fetchall()


async def booth_has_order(
    db: AsyncConnection, order_id: int, booth_id: int
) -> bool:
    query = """
        SELECT 1
        FROM order_items oi
        INNER JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = %s AND p.booth_id = %s
        LIMIT 1
    """
    async with db.cursor() as cur:
        await cur.execute(query, (order_id, booth_id))
        return await cur.fetchone() is not None


async def update_order_status(
    db: AsyncConnection, order_id: int, order_status: str
) -> dict | None:
    query = """
        UPDATE orders
        SET status = %s
        WHERE id = %s
        RETURNING
            id,
            user_id,
            address_id,
            items_total,
            discount_amount,
            shipping_fee,
            service_fee,
            final_amount,
            payment_method,
            status,
            created_at
    """
    async with db.cursor() as cur:
        await cur.execute(query, (order_status, order_id))
        return await cur.fetchone()
