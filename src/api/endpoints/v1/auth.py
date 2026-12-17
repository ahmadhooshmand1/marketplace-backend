from fastapi import APIRouter, Depends, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    LogoutResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from src.services import auth as auth_service
from src.utils.rate_limiter import (
    login_rate_limiter,
    refresh_rate_limiter,
    register_rate_limiter,
)

router = APIRouter(prefix="/v1/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(register_rate_limiter)],
)
async def register(body: RegisterRequest):
    return await auth_service.register(body)


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(login_rate_limiter)],
)
async def login(body: LoginRequest):
    return await auth_service.login(body)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    dependencies=[Depends(refresh_rate_limiter)],
)
async def refresh(body: RefreshRequest, db: AsyncConnection = Depends(get_db)):
    return await auth_service.refresh(db, body.refresh_token)


@router.post("/logout", response_model=LogoutResponse)
async def logout(body: LogoutRequest, db: AsyncConnection = Depends(get_db)):
    return await auth_service.logout(db, body.refresh_token)