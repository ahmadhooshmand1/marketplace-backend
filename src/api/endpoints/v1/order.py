from fastapi import APIRouter, Depends, Query, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.order import OrderCreate, OrderResponse, OrderStatusUpdate
from src.services import order as order_service
from src.utils.security import get_current_user_id

router = APIRouter(tags=["Orders"])


@router.post(
    "/v1/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    body: OrderCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await order_service.create_order(db, user_id, body)


@router.get("/v1/users/me/orders", response_model=list[OrderResponse])
async def list_my_orders(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await order_service.list_my_orders(db, user_id, limit, offset, q=q)


@router.get("/v1/users/me/orders/{order_id}", response_model=OrderResponse)
async def get_my_order(
    order_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await order_service.get_my_order(db, user_id, order_id)


@router.get("/v1/booths/me/orders", response_model=list[OrderResponse])
async def list_my_booth_orders(
    q: str | None = Query(default=None, min_length=1, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await order_service.list_my_booth_orders(db, user_id, limit, offset, q=q)


@router.patch("/v1/booths/me/orders/{order_id}", response_model=OrderResponse)
async def update_my_booth_order_status(
    order_id: int,
    body: OrderStatusUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await order_service.update_my_booth_order_status(
        db, user_id, order_id, body
    )
