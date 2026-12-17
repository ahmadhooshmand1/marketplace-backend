from fastapi import APIRouter, Depends, Query, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.review import ReviewCreate, ReviewResponse
from src.services import review as review_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/products", tags=["Reviews"])


@router.post(
    "/{product_id}/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_review(
    product_id: int,
    body: ReviewCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await review_service.create_review(db, user_id, product_id, body)


@router.get("/{product_id}/reviews", response_model=list[ReviewResponse])
async def list_product_reviews(
    product_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncConnection = Depends(get_db),
):
    return await review_service.list_product_reviews(db, product_id, limit, offset)