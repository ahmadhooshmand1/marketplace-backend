from fastapi import HTTPException, status
from psycopg import Connection, errors

from src.repositories import booth as booth_repo
from src.schemas.booth import BoothCreate, BoothUpdate


def create_booth(db: Connection, user_id: int, body: BoothCreate) -> dict:
    try:
        booth = booth_repo.create_booth(
            db=db,
            user_id=user_id,
            name=body.name,
            slug=body.slug,
            city=body.city,
            description=body.description,
        )
    except errors.UniqueViolation:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booth slug already exists",
        )
    db.commit()
    return booth


def list_booths(
    db: Connection, city: str | None, limit: int, offset: int
) -> list[dict]:
    return booth_repo.list_booths(db, city, limit, offset)


def list_my_booths(db: Connection, user_id: int) -> list[dict]:
    return booth_repo.get_booths_by_user(db, user_id)


def get_booth(db: Connection, booth_id: int) -> dict:
    booth = booth_repo.get_booth_by_id(db, booth_id)
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    return booth


def update_booth(
    db: Connection, user_id: int, booth_id: int, body: BoothUpdate
) -> dict:
    try:
        booth = booth_repo.update_booth(
            db=db,
            booth_id=booth_id,
            user_id=user_id,
            name=body.name,
            slug=body.slug,
            city=body.city,
            description=body.description,
        )
    except errors.UniqueViolation:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booth slug already exists",
        )
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    db.commit()
    return booth


def delete_booth(db: Connection, user_id: int, booth_id: int) -> None:
    deleted = booth_repo.delete_booth(db, booth_id, user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    db.commit()