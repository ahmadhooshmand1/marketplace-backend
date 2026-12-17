from fastapi import APIRouter, Depends, Query, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.booth import BoothCreate, BoothDetailResponse, BoothResponse, BoothUpdate
from src.schemas.product import ProductResponse
from src.services import booth as booth_service
from src.services import product as product_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/booths", tags=["Booths"])


@router.post("", response_model=BoothResponse, status_code=status.HTTP_201_CREATED)
async def create_booth(
    body: BoothCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await booth_service.create_booth(db, user_id, body)


@router.get("", response_model=list[BoothResponse])
async def list_booths(
    city: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncConnection = Depends(get_db),
):
    return await booth_service.list_booths(db, city, limit, offset)


@router.get("/me", response_model=list[BoothResponse])
async def list_my_booths(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await booth_service.list_my_booths(db, user_id)


@router.patch("/me", response_model=BoothResponse)
async def update_my_booth(
    body: BoothUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await booth_service.update_booth(db, user_id, body)


@router.get("/{slug}", response_model=BoothDetailResponse)
async def get_booth(
    slug: str,
    db: AsyncConnection = Depends(get_db),
):
    return await booth_service.get_booth_by_slug(db, slug)


@router.delete("/{booth_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_booth(
    booth_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    await booth_service.delete_booth(db, user_id, booth_id)


@router.get("/{booth_id}/products", response_model=list[ProductResponse])
async def list_booth_products(
    booth_id: int,
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncConnection = Depends(get_db),
):
    return await product_service.list_booth_products(
        db, booth_id, min_price, max_price, limit, offset
    )