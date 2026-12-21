from datetime import datetime

from pydantic import BaseModel, Field


class WalletDepositRequest(BaseModel):
    amount: int = Field(..., gt=0)
    idempotency_key: str = Field(..., min_length=8, max_length=100)


class WalletResponse(BaseModel):
    id: int
    user_id: int
    balance: int
    updated_at: datetime


class WalletTransactionResponse(BaseModel):
    id: int
    wallet_id: int
    amount: int
    transaction_type: str
    idempotency_key: str
    created_at: datetime


class WalletDepositResponse(BaseModel):
    wallet: WalletResponse
    transaction: WalletTransactionResponse
    idempotent_replay: bool
