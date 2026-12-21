from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from src.services import product as product_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/products", tags=["Products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    body: ProductCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await product_service.create_product(db, user_id, body)


@router.get("", response_model=list[ProductResponse])
async def list_products(
    booth_id: int | None = Query(default=None, gt=0),
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    city: str | None = Query(default=None, min_length=1, max_length=100),
    min_rating: float | None = Query(default=None, ge=1.0, le=5.0),
    q: str | None = Query(default=None, min_length=1, max_length=100),
    sort_by: Literal["newest", "price_asc", "price_desc", "best_selling", "top_rated"] = Query(
        default="newest"
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncConnection = Depends(get_db),
):
    return await product_service.list_products(
        db=db,
        booth_id=booth_id,
        min_price=min_price,
        max_price=max_price,
        limit=limit,
        offset=offset,
        city=city,
        min_rating=min_rating,
        q=q,
        sort_by=sort_by,
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: AsyncConnection = Depends(get_db),
):
    return await product_service.get_product(db, product_id)


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    body: ProductUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await product_service.update_product(db, user_id, product_id, body)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    await product_service.delete_product(db, user_id, product_id)
