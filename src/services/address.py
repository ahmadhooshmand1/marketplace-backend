from fastapi import HTTPException, status
from psycopg import Connection, errors

from src.repositories import address as address_repo
from src.schemas.address import AddressCreate, AddressUpdate


def create_address(db: Connection, user_id: int, body: AddressCreate) -> dict:
    address = address_repo.create_address(
        db=db,
        user_id=user_id,
        recipient_name=body.recipient_name,
        phone_number=body.phone_number,
        province=body.province,
        city=body.city,
        address_line=body.address_line,
        plaque=body.plaque,
    )
    db.commit()
    return address


def list_addresses(db: Connection, user_id: int) -> list[dict]:
    return address_repo.get_addresses_by_user(db, user_id)


def get_address(db: Connection, user_id: int, address_id: int) -> dict:
    address = address_repo.get_address_by_id(db, address_id, user_id)
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found",
        )
    return address


def update_address(
    db: Connection, user_id: int, address_id: int, body: AddressUpdate
) -> dict:
    address = address_repo.update_address(
        db=db,
        address_id=address_id,
        user_id=user_id,
        recipient_name=body.recipient_name,
        phone_number=body.phone_number,
        province=body.province,
        city=body.city,
        address_line=body.address_line,
        plaque=body.plaque,
    )
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found",
        )
    db.commit()
    return address


def delete_address(db: Connection, user_id: int, address_id: int) -> None:
    try:
        deleted = address_repo.delete_address(db, address_id, user_id)
    except errors.ForeignKeyViolation:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete an address used in existing orders",
        )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found",
        )
    db.commit()