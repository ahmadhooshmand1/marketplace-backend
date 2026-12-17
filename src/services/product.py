from fastapi import HTTPException, status
from psycopg import AsyncConnection, errors

from src.repositories import booth as booth_repo
from src.repositories import product as product_repo
from src.schemas.product import ProductCreate, ProductUpdate


async def create_product(
    db: AsyncConnection, user_id: int, body: ProductCreate
) -> dict:
    booth = await booth_repo.get_booth_by_id(db, body.booth_id)
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    if booth["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to add products to this booth",
        )

    product = await product_repo.create_product(
        db=db,
        user_id=user_id,
        booth_id=body.booth_id,
        title=body.title,
        description=body.description,
        price=body.price,
        stock=body.stock,
        lead_time_days=body.lead_time_days,
    )
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    await db.commit()
    return product


async def list_products(
    db: AsyncConnection,
    booth_id: int | None,
    min_price: int | None,
    max_price: int | None,
    limit: int,
    offset: int,
) -> list[dict]:
    return await product_repo.list_products(
        db, booth_id, min_price, max_price, limit, offset
    )


async def list_booth_products(
    db: AsyncConnection,
    booth_id: int,
    min_price: int | None,
    max_price: int | None,
    limit: int,
    offset: int,
) -> list[dict]:
    booth = await booth_repo.get_booth_by_id(db, booth_id)
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    return await product_repo.list_products(
        db, booth_id, min_price, max_price, limit, offset
    )


async def get_product(db: AsyncConnection, product_id: int) -> dict:
    product = await product_repo.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


async def update_product(
    db: AsyncConnection, user_id: int, product_id: int, body: ProductUpdate
) -> dict:
    owner_row = await product_repo.get_product_owner(db, product_id)
    if not owner_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    if owner_row["owner_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this product",
        )

    product = await product_repo.update_product(
        db=db,
        product_id=product_id,
        user_id=user_id,
        title=body.title,
        description=body.description,
        price=body.price,
        stock=body.stock,
        lead_time_days=body.lead_time_days,
    )
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    await db.commit()
    return product


async def delete_product(db: AsyncConnection, user_id: int, product_id: int) -> None:
    owner_row = await product_repo.get_product_owner(db, product_id)
    if not owner_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    if owner_row["owner_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this product",
        )

    try:
        deleted = await product_repo.delete_product(db, product_id, user_id)
    except errors.ForeignKeyViolation:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a product used in existing orders",
        )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    await db.commit()