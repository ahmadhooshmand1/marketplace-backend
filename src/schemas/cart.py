from datetime import datetime

from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1, le=100)
    is_saved_for_later: bool = False


class CartItemUpdate(BaseModel):
    quantity: int | None = Field(default=None, ge=1, le=100)
    is_saved_for_later: bool | None = None


class CartItemResponse(BaseModel):
    id: int
    product_id: int
    booth_id: int
    title: str
    price: int
    stock: int
    quantity: int
    subtotal: int
    is_saved_for_later: bool
    created_at: datetime


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    items_total: int
