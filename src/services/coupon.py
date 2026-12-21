from fastapi import HTTPException, status
from psycopg import AsyncConnection, errors

from src.repositories import booth as booth_repo
from src.repositories import coupon as coupon_repo
from src.schemas.coupon import CouponCreate, CouponValidateRequest


async def create_coupon(
    db: AsyncConnection, user_id: int, body: CouponCreate
) -> dict:
    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must have a booth to create coupons",
        )

    code = body.code.strip().upper()
    try:
        coupon = await coupon_repo.create_coupon(
            db=db,
            booth_id=booths[0]["id"],
            code=code,
            discount_amount=body.discount_amount,
            min_order_amount=body.min_order_amount,
        )
    except errors.UniqueViolation:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Coupon code already exists",
        )

    await db.commit()
    return coupon


async def list_my_coupons(db: AsyncConnection, user_id: int) -> list[dict]:
    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths:
        return []
    return await coupon_repo.list_coupons_by_booth(db, booths[0]["id"])


async def resolve_coupon_discount(
    db: AsyncConnection,
    code: str,
    order_amount: int,
    booth_ids: set[int] | None = None,
) -> tuple[dict, int]:
    coupon = await coupon_repo.get_coupon_by_code(db, code.strip().upper())
    if not coupon:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Coupon not found",
        )

    if coupon["booth_id"] is not None and booth_ids is not None:
        if coupon["booth_id"] not in booth_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Coupon is not applicable to items in this order",
            )

    if order_amount < coupon["min_order_amount"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Minimum order amount for this coupon is {coupon['min_order_amount']}",
        )

    applied_discount = min(coupon["discount_amount"], order_amount)
    return coupon, applied_discount


async def validate_coupon(
    db: AsyncConnection, body: CouponValidateRequest
) -> dict:
    booth_ids = {body.booth_id} if body.booth_id is not None else None
    coupon, applied_discount = await resolve_coupon_discount(
        db=db,
        code=body.code,
        order_amount=body.order_amount,
        booth_ids=booth_ids,
    )
    return {
        "coupon": coupon,
        "applied_discount": applied_discount,
        "final_amount": body.order_amount - applied_discount,
    }


async def delete_coupon(
    db: AsyncConnection, user_id: int, coupon_id: int
) -> None:
    coupon = await coupon_repo.get_coupon_by_id(db, coupon_id)
    if not coupon:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Coupon not found",
        )

    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths or coupon["booth_id"] != booths[0]["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this coupon",
        )

    await coupon_repo.delete_coupon(db, coupon_id, booths[0]["id"])
    await db.commit()
