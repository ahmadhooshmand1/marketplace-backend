from fastapi import HTTPException, status
from psycopg import Connection

from src.repositories import product as product_repo
from src.repositories import review as review_repo
from src.schemas.review import ReviewCreate


def create_review(
    db: Connection, user_id: int, product_id: int, body: ReviewCreate
) -> dict:
    product = product_repo.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    review = review_repo.create_review(
        db=db,
        user_id=user_id,
        product_id=product_id,
        rating=body.rating,
        comment=body.comment,
    )
    db.commit()
    return review


def list_product_reviews(
    db: Connection, product_id: int, limit: int, offset: int
) -> list[dict]:
    product = product_repo.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return review_repo.list_product_reviews(db, product_id, limit, offset)