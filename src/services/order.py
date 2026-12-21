from uuid import uuid4

from fastapi import HTTPException, status
from psycopg import AsyncConnection

from src.repositories import booth as booth_repo
from src.repositories import cart as cart_repo
from src.repositories import order as order_repo
from src.schemas.order import OrderCreate, OrderStatusUpdate
from src.services import analytics as analytics_service
from src.services import coupon as coupon_service
from src.services import wallet as wallet_service

FREE_SHIPPING_THRESHOLD = 1_000_000
STANDARD_SHIPPING_FEE = 50_000
SERVICE_FEE_RATE = 0.02


async def _attach_items(db: AsyncConnection, orders: list[dict]) -> list[dict]:
    if not orders:
        return []
    order_ids = [o["id"] for o in orders]
    all_items = await order_repo.get_order_items_by_order_ids(db, order_ids)
    items_map: dict[int, list[dict]] = {oid: [] for oid in order_ids}
    for item in all_items:
        items_map[item["order_id"]].append(item)

    result = []
    for order in orders:
        enriched = dict(order)
        enriched["items"] = items_map[order["id"]]
        result.append(enriched)
    return result


async def create_order(
    db: AsyncConnection, user_id: int, body: OrderCreate
) -> dict:
    if not await order_repo.address_belongs_to_user(db, body.address_id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found",
        )

    cart = await cart_repo.get_cart_by_user(db, user_id)
    if not cart:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cart is empty",
        )

    active_items = await cart_repo.get_cart_items(db, cart["id"], only_active=True)
    if not active_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active items in cart",
        )

    product_ids = sorted({item["product_id"] for item in active_items})
    locked_products = await order_repo.lock_products_for_order(db, product_ids)
    products_by_id = {p["id"]: p for p in locked_products}

    items_total = 0
    booth_ids: set[int] = set()
    for item in active_items:
        product = products_by_id.get(item["product_id"])
        if not product:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product {item['product_id']} not found",
            )
        if product["stock"] < item["quantity"]:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for product {product['id']}. Available: {product['stock']}",
            )
        items_total += product["price"] * item["quantity"]
        booth_ids.add(product["booth_id"])

    discount_amount = 0
    if body.coupon_code:
        try:
            _, discount_amount = await coupon_service.resolve_coupon_discount(
                db=db,
                code=body.coupon_code,
                order_amount=items_total,
                booth_ids=booth_ids,
            )
        except HTTPException:
            await db.rollback()
            raise

    shipping_fee = 0 if items_total >= FREE_SHIPPING_THRESHOLD else STANDARD_SHIPPING_FEE
    service_fee = int(items_total * SERVICE_FEE_RATE)
    final_amount = max(0, items_total - discount_amount + shipping_fee + service_fee)

    try:
        for item in active_items:
            await order_repo.decrement_product_stock(
                db, item["product_id"], item["quantity"]
            )

        if body.payment_method == "wallet":
            if final_amount > 0:
                idem_key = body.idempotency_key or f"order-{user_id}-{uuid4().hex}"
                await wallet_service.debit_in_transaction(
                    db=db,
                    user_id=user_id,
                    amount=final_amount,
                    idempotency_key=idem_key,
                )
            order_status = "paid"
        else:
            order_status = "paid" if final_amount == 0 else "pending"

        order = await order_repo.create_order(
            db=db,
            user_id=user_id,
            address_id=body.address_id,
            items_total=items_total,
            discount_amount=discount_amount,
            shipping_fee=shipping_fee,
            service_fee=service_fee,
            final_amount=final_amount,
            payment_method=body.payment_method,
            order_status=order_status,
        )

        created_items = []
        for item in active_items:
            product = products_by_id[item["product_id"]]
            row = await order_repo.create_order_item(
                db=db,
                order_id=order["id"],
                product_id=item["product_id"],
                quantity=item["quantity"],
                price_at_purchase=product["price"],
            )
            created_items.append(
                {
                    "id": row["id"],
                    "product_id": row["product_id"],
                    "booth_id": product["booth_id"],
                    "title": product["title"],
                    "quantity": row["quantity"],
                    "price_at_purchase": row["price_at_purchase"],
                }
            )

        await cart_repo.clear_cart(db, cart["id"], only_active=True)
        await db.commit()
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise

    await analytics_service.invalidate_booth_sales_cache(booth_ids)

    result = dict(order)
    result["items"] = created_items
    return result


async def list_my_orders(
    db: AsyncConnection,
    user_id: int,
    limit: int,
    offset: int,
    q: str | None = None,
) -> list[dict]:
    orders = await order_repo.list_orders_by_user(db, user_id, limit, offset, q=q)
    return await _attach_items(db, orders)


async def get_my_order(
    db: AsyncConnection, user_id: int, order_id: int
) -> dict:
    order = await order_repo.get_order_by_id(db, order_id)
    if not order or order["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )
    enriched = await _attach_items(db, [order])
    return enriched[0]


async def list_my_booth_orders(
    db: AsyncConnection,
    user_id: int,
    limit: int,
    offset: int,
    q: str | None = None,
) -> list[dict]:
    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    orders = await order_repo.list_orders_by_booth(
        db, booths[0]["id"], limit, offset, q=q
    )
    return await _attach_items(db, orders)


async def update_my_booth_order_status(
    db: AsyncConnection, user_id: int, order_id: int, body: OrderStatusUpdate
) -> dict:
    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must have a booth to update order status",
        )

    order = await order_repo.get_order_by_id(db, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    if not await order_repo.booth_has_order(db, order_id, booths[0]["id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This order does not belong to your booth",
        )

    updated = await order_repo.update_order_status(db, order_id, body.status)
    await db.commit()
    await analytics_service.invalidate_booth_sales_cache({booths[0]["id"]})
    enriched = await _attach_items(db, [updated])
    return enriched[0]
