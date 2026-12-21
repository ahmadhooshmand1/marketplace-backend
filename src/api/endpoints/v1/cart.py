from fastapi import APIRouter, Depends, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.cart import (
    CartItemAdd,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
)
from src.services import cart as cart_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/cart", tags=["Cart"])


@router.get("", response_model=CartResponse)
async def get_cart(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await cart_service.get_cart(db, user_id)


@router.post(
    "/items",
    response_model=CartItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_cart_item(
    body: CartItemAdd,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await cart_service.add_cart_item(db, user_id, body)


@router.patch("/items/{product_id}", response_model=CartItemResponse)
async def update_cart_item(
    product_id: int,
    body: CartItemUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await cart_service.update_cart_item(db, user_id, product_id, body)


@router.delete("/items/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_cart_item(
    product_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    await cart_service.remove_cart_item(db, user_id, product_id)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_cart(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    await cart_service.clear_cart(db, user_id)
