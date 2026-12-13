from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserMeResponse(BaseModel):
    id: int
    full_name: str
    phone_number: str
    email: EmailStr | None = None
    has_booth: bool
    created_at: datetime


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None


class UserUpdateResponse(BaseModel):
    id: int
    full_name: str
    phone_number: str
    email: EmailStr | None = None