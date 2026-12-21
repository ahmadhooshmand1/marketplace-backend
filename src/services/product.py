from fastapi import HTTPException, status
from psycopg import AsyncConnection, errors

from src.repositories import booth as booth_repo
from src.repositories import product as product_repo
from src.schemas.product import ProductCreate, ProductUpdate


async def create_product(
    db: AsyncConnection, user_id: int, body: ProductCreate
) -> dict:
    booths = await booth_repo.get_booths_by_user(db, user_id)
    if not booths:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must create a booth before adding products",
        )
    product = await product_repo.create_product(
        db=db,
        booth_id=booths[0]["id"],
        title=body.title,
        description=body.description,
        price=body.price,
        stock=body.stock,
        lead_time_days=body.lead_time_days,
    )
    await db.commit()
    return product


async def get_product(db: AsyncConnection, product_id: int) -> dict:
    product = await product_repo.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


async def list_products(
    db: AsyncConnection,
    booth_id: int | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    limit: int = 20,
    offset: int = 0,
    city: str | None = None,
    min_rating: float | None = None,
    q: str | None = None,
    sort_by: str = "newest",
) -> list[dict]:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="min_price cannot be greater than max_price",
        )
    return await product_repo.list_products(
        db=db,
        booth_id=booth_id,
        min_price=min_price,
        max_price=max_price,
        limit=limit,
        offset=offset,
        city=city,
        min_rating=min_rating,
        q=q,
        sort_by=sort_by,
    )


async def update_product(
    db: AsyncConnection, user_id: int, product_id: int, body: ProductUpdate
) -> dict:
    product = await product_repo.get_product_with_owner(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    if product["owner_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this product",
        )

    updated = await product_repo.update_product(
        db=db,
        product_id=product_id,
        title=body.title,
        description=body.description,
        price=body.price,
        stock=body.stock,
        lead_time_days=body.lead_time_days,
    )
    await db.commit()
    return updated


async def delete_product(
    db: AsyncConnection, user_id: int, product_id: int
) -> None:
    product = await product_repo.get_product_with_owner(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    if product["owner_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this product",
        )

    try:
        await product_repo.delete_product(db, product_id)
        await db.commit()
    except errors.ForeignKeyViolation:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete product referenced in existing orders",
        )
