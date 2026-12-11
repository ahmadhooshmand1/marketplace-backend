from datetime import datetime

from pydantic import BaseModel, Field


class BoothCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    slug: str = Field(..., min_length=2, max_length=150, pattern=r"^[a-z0-9-]+$")
    city: str = Field(..., min_length=2, max_length=100)
    description: str | None = None


class BoothUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None


class BoothResponse(BaseModel):
    id: int
    user_id: int
    name: str
    slug: str
    city: str
    description: str | None
    created_at: datetime
    
class BoothDetailResponse(BoothResponse):
    products_count: int
    average_rating: float
    reviews_count: int