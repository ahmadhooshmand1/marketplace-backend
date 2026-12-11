from datetime import datetime

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    booth_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    price: int = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)
    lead_time_days: int = Field(default=1, ge=0)


class ProductUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    price: int | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    lead_time_days: int | None = Field(default=None, ge=0)


class ProductResponse(BaseModel):
    id: int
    booth_id: int
    title: str
    description: str | None
    price: int
    stock: int
    lead_time_days: int
    created_at: datetime