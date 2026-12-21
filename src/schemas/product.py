from datetime import datetime

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    price: int = Field(..., ge=0)
    stock: int = Field(default=0, ge=0)
    lead_time_days: int = Field(default=1, ge=1, le=60)


class ProductUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    price: int | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    lead_time_days: int | None = Field(default=None, ge=1, le=60)


class ProductResponse(BaseModel):
    id: int
    booth_id: int
    title: str
    description: str | None
    price: int
    stock: int
    lead_time_days: int
    created_at: datetime
    booth_city: str | None = None
    avg_rating: float | None = None
    sales_count: int | None = None
