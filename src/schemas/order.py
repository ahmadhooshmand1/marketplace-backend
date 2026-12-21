from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    address_id: int = Field(..., gt=0)
    coupon_code: str | None = Field(default=None, min_length=3, max_length=50)
    payment_method: Literal["wallet", "online"] = "wallet"
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=100)


class OrderStatusUpdate(BaseModel):
    status: Literal["pending", "paid", "processing", "shipped", "delivered", "cancelled"]


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    booth_id: int
    title: str
    quantity: int
    price_at_purchase: int


class OrderResponse(BaseModel):
    id: int
    user_id: int
    address_id: int
    items_total: int
    discount_amount: int
    shipping_fee: int
    service_fee: int
    final_amount: int
    payment_method: str
    status: str
    created_at: datetime
    items: list[OrderItemResponse]
