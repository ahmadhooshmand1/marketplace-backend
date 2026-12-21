from fastapi import HTTPException, status
from psycopg import AsyncConnection

from src.repositories import cart as cart_repo
from src.repositories import product as product_repo
from src.schemas.cart import CartItemAdd, CartItemUpdate


async def get_cart(db: AsyncConnection, user_id: int) -> dict:
    cart = await cart_repo.get_cart_by_user(db, user_id)
    if not cart:
        return {"items": [], "items_total": 0}

    items = await cart_repo.get_cart_items(db, cart["id"])
    items_total = sum(
        item["subtotal"] for item in items if not item["is_saved_for_later"]
    )
    return {"items": items, "items_total": items_total}


async def add_cart_item(
    db: AsyncConnection, user_id: int, body: CartItemAdd
) -> dict:
    product = await product_repo.get_product_by_id(db, body.product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    cart = await cart_repo.get_or_create_cart(db, user_id)
    existing = await cart_repo.get_cart_item(db, cart["id"], body.product_id)
    new_quantity = (existing["quantity"] if existing else 0) + body.quantity

    if new_quantity > product["stock"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock. Available: {product['stock']}",
        )

    item = await cart_repo.upsert_cart_item(
        db=db,
        cart_id=cart["id"],
        product_id=body.product_id,
        quantity=new_quantity,
        is_saved_for_later=body.is_saved_for_later,
    )
    await db.commit()
    return item


async def update_cart_item(
    db: AsyncConnection, user_id: int, product_id: int, body: CartItemUpdate
) -> dict:
    cart = await cart_repo.get_cart_by_user(db, user_id)
    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )

    if body.quantity is not None:
        product = await product_repo.get_product_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        if body.quantity > product["stock"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available: {product['stock']}",
            )

    item = await cart_repo.update_cart_item(
        db=db,
        cart_id=cart["id"],
        product_id=product_id,
        quantity=body.quantity,
        is_saved_for_later=body.is_saved_for_later,
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )
    await db.commit()
    return item


async def remove_cart_item(
    db: AsyncConnection, user_id: int, product_id: int
) -> None:
    cart = await cart_repo.get_cart_by_user(db, user_id)
    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )

    deleted = await cart_repo.delete_cart_item(db, cart["id"], product_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )
    await db.commit()


async def clear_cart(db: AsyncConnection, user_id: int) -> None:
    cart = await cart_repo.get_cart_by_user(db, user_id)
    if not cart:
        return
    await cart_repo.clear_cart(db, cart["id"], only_active=False)
    await db.commit()
