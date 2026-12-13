import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from psycopg import Connection, errors

from src.repositories import auth as auth_repo
from src.repositories import user as user_repo
from src.schemas.auth import LoginRequest, RegisterRequest
from src.utils.security import (
    create_access_token,
    generate_refresh_token,
    get_refresh_token_expiry,
    hash_password,
    hash_refresh_token,
    verify_dummy_password,
    verify_password,
)


def _issue_token_pair(
    db: Connection,
    user_id: int,
    family_id: uuid.UUID | None = None,
) -> tuple[str, str]:
    access_token = create_access_token(user_id)
    raw_refresh_token = generate_refresh_token()
    token_hash = hash_refresh_token(raw_refresh_token)
    expires_at = get_refresh_token_expiry()

    auth_repo.create_refresh_token(
        db=db,
        user_id=user_id,
        token_hash=token_hash,
        family_id=family_id or uuid.uuid4(),
        expires_at=expires_at,
    )
    return access_token, raw_refresh_token


def register(db: Connection, data: RegisterRequest) -> dict:
    password_hash = hash_password(data.password)

    try:
        user = user_repo.create_user(
            db=db,
            full_name=data.full_name,
            phone_number=data.phone_number,
            password_hash=password_hash,
            email=data.email,
        )
    except errors.UniqueViolation as exc:
        db.rollback()
        constraint = exc.diag.constraint_name
        if constraint == "users_phone_number_key":
            detail = "Phone number is already registered."
        elif constraint == "users_email_key":
            detail = "Email is already registered."
        else:
            detail = "User with these credentials already exists."
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
        )

    access_token, refresh_token = _issue_token_pair(db, user["id"])
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": user,
    }


def login(db: Connection, data: LoginRequest) -> dict:
    invalid_credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid phone number or password.",
    )

    user = user_repo.get_user_auth_by_phone(db, data.phone_number)
    if not user:
        verify_dummy_password(data.password)
        raise invalid_credentials_exc

    if not verify_password(data.password, user["password_hash"]):
        raise invalid_credentials_exc

    access_token, refresh_token = _issue_token_pair(db, user["id"])
    db.commit()

    user_public = dict(user)
    user_public.pop("password_hash", None)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": user_public,
    }


def refresh(db: Connection, raw_refresh_token: str) -> dict:
    token_hash = hash_refresh_token(raw_refresh_token)
    token_row = auth_repo.get_refresh_token_for_update(db, token_hash)

    if not token_row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    # Reuse Detection: revoked token used again -> revoke entire session family
    if token_row["revoked_at"] is not None:
        auth_repo.revoke_token_family(db, token_row["family_id"])
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected. Session revoked.",
        )

    if token_row["expires_at"] <= datetime.now(timezone.utc):
        auth_repo.revoke_token_by_id(db, token_row["id"])
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )

    # Token Rotation: revoke current token and issue a fresh pair in the same family
    auth_repo.revoke_token_by_id(db, token_row["id"])
    access_token, new_refresh_token = _issue_token_pair(
        db=db,
        user_id=token_row["user_id"],
        family_id=token_row["family_id"],
    )
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


def logout(db: Connection, raw_refresh_token: str) -> dict:
    token_hash = hash_refresh_token(raw_refresh_token)
    auth_repo.revoke_token_by_hash(db, token_hash)
    db.commit()
    return {"detail": "Logged out successfully."}