from fastapi import APIRouter, Depends, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.coupon import (
    CouponCreate,
    CouponResponse,
    CouponValidateRequest,
    CouponValidateResponse,
)
from src.services import coupon as coupon_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/coupons", tags=["Coupons"])


@router.post("", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
async def create_coupon(
    body: CouponCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await coupon_service.create_coupon(db, user_id, body)


@router.get("/me", response_model=list[CouponResponse])
async def list_my_coupons(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await coupon_service.list_my_coupons(db, user_id)


@router.post("/validate", response_model=CouponValidateResponse)
async def validate_coupon(
    body: CouponValidateRequest,
    _: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await coupon_service.validate_coupon(db, body)


@router.delete("/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_coupon(
    coupon_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    await coupon_service.delete_coupon(db, user_id, coupon_id)
