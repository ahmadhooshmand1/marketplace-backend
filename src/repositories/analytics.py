from psycopg import AsyncConnection


async def get_booth_sales_stats(db: AsyncConnection, booth_id: int) -> dict:
    summary_query = """
        SELECT
            COUNT(DISTINCT o.id)::int AS total_orders,
            COALESCE(SUM(oi.quantity), 0)::int AS total_items_sold,
            COALESCE(SUM(oi.quantity * oi.price_at_purchase), 0)::bigint AS total_revenue,
            COALESCE(
                ROUND(
                    SUM(oi.quantity * oi.price_at_purchase)::numeric
                    / NULLIF(COUNT(DISTINCT o.id), 0),
                    2
                ),
                0
            )::float AS avg_order_value
        FROM order_items oi
        INNER JOIN orders o ON o.id = oi.order_id
        INNER JOIN products p ON p.id = oi.product_id
        WHERE p.booth_id = %s AND o.status != 'cancelled'
    """
    top_products_query = """
        SELECT
            p.id AS product_id,
            p.booth_id,
            p.title,
            SUM(oi.quantity)::int AS units_sold,
            SUM(oi.quantity * oi.price_at_purchase)::bigint AS revenue
        FROM order_items oi
        INNER JOIN orders o ON o.id = oi.order_id
        INNER JOIN products p ON p.id = oi.product_id
        WHERE p.booth_id = %s AND o.status != 'cancelled'
        GROUP BY p.id, p.booth_id, p.title
        ORDER BY units_sold DESC, revenue DESC
        LIMIT 5
    """
    async with db.cursor() as cur:
        await cur.execute(summary_query, (booth_id,))
        summary = await cur.fetchone()
        await cur.execute(top_products_query, (booth_id,))
        top_products = await cur.fetchall()

    return {
        "booth_id": booth_id,
        "total_orders": summary["total_orders"],
        "total_items_sold": summary["total_items_sold"],
        "total_revenue": summary["total_revenue"],
        "avg_order_value": summary["avg_order_value"],
        "top_products": top_products,
    }


async def get_platform_stats(db: AsyncConnection) -> dict:
    summary_query = """
        SELECT
            COUNT(*)::int AS total_orders,
            COALESCE(SUM(final_amount), 0)::bigint AS total_revenue,
            COALESCE(ROUND(AVG(final_amount)::numeric, 2), 0)::float AS avg_order_value
        FROM orders
        WHERE status != 'cancelled'
    """
    top_products_query = """
        SELECT
            p.id AS product_id,
            p.booth_id,
            p.title,
            SUM(oi.quantity)::int AS units_sold,
            SUM(oi.quantity * oi.price_at_purchase)::bigint AS revenue
        FROM order_items oi
        INNER JOIN orders o ON o.id = oi.order_id
        INNER JOIN products p ON p.id = oi.product_id
        WHERE o.status != 'cancelled'
        GROUP BY p.id, p.booth_id, p.title
        ORDER BY units_sold DESC, revenue DESC
        LIMIT 10
    """
    async with db.cursor() as cur:
        await cur.execute(summary_query)
        summary = await cur.fetchone()
        await cur.execute(top_products_query)
        top_products = await cur.fetchall()

    return {
        "total_orders": summary["total_orders"],
        "total_revenue": summary["total_revenue"],
        "avg_order_value": summary["avg_order_value"],
        "top_selling_products": top_products,
    }
