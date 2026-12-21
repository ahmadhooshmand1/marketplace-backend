from fastapi import APIRouter, Depends, Query, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.wallet import (
    WalletDepositRequest,
    WalletDepositResponse,
    WalletResponse,
    WalletTransactionResponse,
)
from src.services import wallet as wallet_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/wallet", tags=["Wallet"])


@router.get("", response_model=WalletResponse)
async def get_wallet(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await wallet_service.get_my_wallet(db, user_id)


@router.post(
    "/deposit",
    response_model=WalletDepositResponse,
    status_code=status.HTTP_201_CREATED,
)
async def deposit_wallet(
    body: WalletDepositRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await wallet_service.deposit(db, user_id, body)


@router.get("/transactions", response_model=list[WalletTransactionResponse])
async def list_wallet_transactions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await wallet_service.list_my_transactions(db, user_id, limit, offset)
