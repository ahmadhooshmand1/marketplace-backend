from fastapi import APIRouter, Depends, status
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.address import AddressCreate, AddressResponse, AddressUpdate
from src.services import address as address_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/users/me/addresses", tags=["Addresses"])


@router.post("", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
async def create_address(
    body: AddressCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await address_service.create_address(db, user_id, body)


@router.get("", response_model=list[AddressResponse])
async def list_addresses(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await address_service.list_addresses(db, user_id)


@router.get("/{address_id}", response_model=AddressResponse)
async def get_address(
    address_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await address_service.get_address(db, user_id, address_id)


@router.patch("/{address_id}", response_model=AddressResponse)
async def update_address(
    address_id: int,
    body: AddressUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await address_service.update_address(db, user_id, address_id, body)


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_address(
    address_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    await address_service.delete_address(db, user_id, address_id)