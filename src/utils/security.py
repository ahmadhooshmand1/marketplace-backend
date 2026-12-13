import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from src.config import settings

# --- Password Hashing (Argon2id) ---
_password_hash = PasswordHash.recommended()
_DUMMY_PASSWORD_HASH = _password_hash.hash("dummy-password-for-timing-protection")

# auto_error=False so missing token returns 401 instead of 403
_bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2id + automatic random salt."""
    return _password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against Argon2id hash with constant-time fallback."""
    try:
        return _password_hash.verify(plain_password, hashed_password)
    except (UnknownHashError, HashVerificationError):
        # Keeps response time consistent even for legacy '!UNSET!' or malformed rows
        _password_hash.verify(plain_password, _DUMMY_PASSWORD_HASH)
        return False


def verify_dummy_password(plain_password: str) -> None:
    """Run Argon2id verification when user does not exist to prevent timing enumeration."""
    _password_hash.verify(plain_password, _DUMMY_PASSWORD_HASH)


# --- Access Token (Short-lived Stateless JWT) ---
def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "exp", "type"]},
        )
        if payload.get("type") != "access":
            raise credentials_exception
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_exception


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> int:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_access_token(credentials.credentials)


# --- Refresh Token (Opaque High-Entropy Token + SHA-256) ---
def generate_refresh_token() -> str:
    """Generate a cryptographically secure 384-bit URL-safe refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Hash refresh token with SHA-256 (64 hex chars, O(1)) for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def get_refresh_token_expiry() -> datetime:
    """Return UTC expiration timestamp for a new refresh token."""
    return datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)