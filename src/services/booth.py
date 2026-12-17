from fastapi import HTTPException, status
from psycopg import AsyncConnection, errors

from src.repositories import booth as booth_repo
from src.schemas.booth import BoothCreate, BoothUpdate


async def create_booth(db: AsyncConnection, user_id: int, body: BoothCreate) -> dict:
    try:
        booth = await booth_repo.create_booth(
            db=db,
            user_id=user_id,
            name=body.name,
            slug=body.slug,
            city=body.city,
            description=body.description,
        )
    except errors.UniqueViolation as exc:
        await db.rollback()
        constraint = exc.diag.constraint_name or ""
        if "user_id" in constraint:
            detail = "User already has a booth"
        else:
            detail = "Booth slug already exists"
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
        )
    await db.commit()
    return booth


async def list_booths(
    db: AsyncConnection, city: str | None, limit: int, offset: int
) -> list[dict]:
    return await booth_repo.list_booths(db, city, limit, offset)


async def list_my_booths(db: AsyncConnection, user_id: int) -> list[dict]:
    return await booth_repo.get_booths_by_user(db, user_id)


async def get_booth(db: AsyncConnection, booth_id: int) -> dict:
    booth = await booth_repo.get_booth_by_id(db, booth_id)
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    return booth


async def get_booth_by_slug(db: AsyncConnection, slug: str) -> dict:
    booth = await booth_repo.get_booth_by_slug(db, slug)
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    return booth


async def update_booth(db: AsyncConnection, user_id: int, body: BoothUpdate) -> dict:
    booth = await booth_repo.update_booth(
        db=db,
        user_id=user_id,
        name=body.name,
        city=body.city,
        description=body.description,
    )
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    await db.commit()
    return booth


async def delete_booth(db: AsyncConnection, user_id: int, booth_id: int) -> None:
    booth = await booth_repo.get_booth_by_id(db, booth_id)
    if not booth:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    if booth["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this booth",
        )

    try:
        deleted = await booth_repo.delete_booth(db, booth_id, user_id)
    except errors.ForeignKeyViolation:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a booth whose products are used in existing orders",
        )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booth not found",
        )
    await db.commit()