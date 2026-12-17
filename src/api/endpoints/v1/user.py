from fastapi import APIRouter, Depends
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.user import UserMeResponse, UserUpdate, UserUpdateResponse
from src.services import user as user_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1", tags=["Users"])


@router.get("/users/me", response_model=UserMeResponse)
async def get_me(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await user_service.get_me(db, user_id)


@router.patch("/users/me", response_model=UserUpdateResponse)
async def update_me(
    body: UserUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await user_service.update_me(db, user_id, body)