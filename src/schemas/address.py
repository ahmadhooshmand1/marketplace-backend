from datetime import datetime

from pydantic import BaseModel, Field


class AddressCreate(BaseModel):
    recipient_name: str = Field(..., min_length=2, max_length=100)
    phone_number: str = Field(..., min_length=10, max_length=15)
    province: str = Field(..., min_length=2, max_length=100)
    city: str = Field(..., min_length=2, max_length=100)
    address_line: str = Field(..., min_length=5)
    plaque: str | None = Field(default=None, max_length=20)


class AddressUpdate(BaseModel):
    recipient_name: str | None = Field(default=None, min_length=2, max_length=100)
    phone_number: str | None = Field(default=None, min_length=10, max_length=15)
    province: str | None = Field(default=None, min_length=2, max_length=100)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    address_line: str | None = Field(default=None, min_length=5)
    plaque: str | None = Field(default=None, max_length=20)


class AddressResponse(BaseModel):
    id: int
    user_id: int
    recipient_name: str
    phone_number: str
    province: str
    city: str
    address_line: str
    plaque: str | None
    created_at: datetime