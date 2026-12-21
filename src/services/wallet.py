from fastapi import HTTPException, status
from psycopg import AsyncConnection

from src.repositories import wallet as wallet_repo
from src.schemas.wallet import WalletDepositRequest


async def get_my_wallet(db: AsyncConnection, user_id: int) -> dict:
    await wallet_repo.ensure_wallet(db, user_id)
    wallet = await wallet_repo.get_wallet_by_user(db, user_id)
    await db.commit()
    return wallet


async def deposit(
    db: AsyncConnection, user_id: int, body: WalletDepositRequest
) -> dict:
    await wallet_repo.ensure_wallet(db, user_id)
    wallet = await wallet_repo.get_wallet_by_user(db, user_id, for_update=True)

    tx = await wallet_repo.insert_transaction_idempotent(
        db=db,
        wallet_id=wallet["id"],
        amount=body.amount,
        transaction_type="deposit",
        idempotency_key=body.idempotency_key,
    )

    if tx is None:
        existing_tx = await wallet_repo.get_transaction_by_idempotency_key(
            db, body.idempotency_key
        )
        if not existing_tx or existing_tx["wallet_id"] != wallet["id"]:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key already used",
            )
        await db.commit()
        return {
            "wallet": wallet,
            "transaction": existing_tx,
            "idempotent_replay": True,
        }

    updated_wallet = await wallet_repo.adjust_wallet_balance(
        db, wallet["id"], body.amount
    )
    await db.commit()
    return {
        "wallet": updated_wallet,
        "transaction": tx,
        "idempotent_replay": False,
    }


async def debit_in_transaction(
    db: AsyncConnection,
    user_id: int,
    amount: int,
    idempotency_key: str,
) -> tuple[dict, dict]:
    await wallet_repo.ensure_wallet(db, user_id)
    wallet = await wallet_repo.get_wallet_by_user(db, user_id, for_update=True)

    existing_tx = await wallet_repo.get_transaction_by_idempotency_key(
        db, idempotency_key
    )
    if existing_tx:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Payment idempotency key already used",
        )

    if wallet["balance"] < amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient wallet balance. Available: {wallet['balance']}, required: {amount}",
        )

    tx = await wallet_repo.insert_transaction_idempotent(
        db=db,
        wallet_id=wallet["id"],
        amount=-amount,
        transaction_type="order_payment",
        idempotency_key=idempotency_key,
    )
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate payment transaction",
        )

    updated_wallet = await wallet_repo.adjust_wallet_balance(
        db, wallet["id"], -amount
    )
    return updated_wallet, tx


async def list_my_transactions(
    db: AsyncConnection, user_id: int, limit: int, offset: int
) -> list[dict]:
    wallet = await wallet_repo.get_wallet_by_user(db, user_id)
    if not wallet:
        return []
    return await wallet_repo.list_transactions(db, wallet["id"], limit, offset)
