from fastapi import HTTPException, status
from psycopg import Connection, errors

from src.repositories import user as user_repo
from src.schemas.user import UserUpdate


def get_me(db: Connection, user_id: int) -> dict:
    user = user_repo.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or invalid token.",
        )
    return user


def update_me(db: Connection, user_id: int, data: UserUpdate) -> dict:
    if data.email is not None:
        existing = user_repo.get_user_by_email(db, data.email)
        if existing and existing["id"] != user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered.",
            )

    try:
        updated_user = user_repo.update_user(db, user_id, data.full_name, data.email)
    except errors.UniqueViolation:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    db.commit()
    return updated_user