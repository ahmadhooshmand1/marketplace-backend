from datetime import datetime

from pydantic import BaseModel, Field


class CouponCreate(BaseModel):
    code: str = Field(..., min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    discount_amount: int = Field(..., gt=0)
    min_order_amount: int = Field(default=0, ge=0)


class CouponValidateRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=50)
    order_amount: int = Field(..., gt=0)
    booth_id: int | None = Field(default=None, gt=0)


class CouponResponse(BaseModel):
    id: int
    booth_id: int | None
    code: str
    discount_amount: int
    min_order_amount: int
    created_at: datetime


class CouponValidateResponse(BaseModel):
    coupon: CouponResponse
    applied_discount: int
    final_amount: int
