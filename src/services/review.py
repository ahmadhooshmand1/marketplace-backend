from fastapi import HTTPException, status
from psycopg import AsyncConnection

from src.repositories import product as product_repo
from src.repositories import review as review_repo
from src.schemas.review import ReviewCreate


async def create_review(
    db: AsyncConnection, user_id: int, product_id: int, body: ReviewCreate
) -> dict:
    product = await product_repo.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    review = await review_repo.create_review(
        db=db,
        user_id=user_id,
        product_id=product_id,
        rating=body.rating,
        comment=body.comment,
    )
    await db.commit()
    return review


async def list_product_reviews(
    db: AsyncConnection, product_id: int, limit: int, offset: int
) -> list[dict]:
    product = await product_repo.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return await review_repo.list_product_reviews(db, product_id, limit, offset)