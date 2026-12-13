from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    phone_number: str = Field(pattern=r"^09\d{9}$")
    email: EmailStr | None = None
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    phone_number: str = Field(pattern=r"^09\d{9}$")
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=256)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=256)


class AuthUserInfo(BaseModel):
    id: int
    full_name: str
    phone_number: str
    email: EmailStr | None = None
    has_booth: bool


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(TokenResponse):
    user: AuthUserInfo


class LogoutResponse(BaseModel):
    detail: str