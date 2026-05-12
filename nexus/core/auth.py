"""Authentication utilities — password hashing, JWT tokens, FastAPI dependencies."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from nexus.config import settings
from nexus.core.database import get_db
from nexus.core.models import User, APIKey

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token.

    Args:
        data: Payload to encode (must include "sub").
        expires_delta: Custom expiration time. Defaults to 24 hours.

    Returns:
        Encoded JWT string.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency to resolve the current authenticated user.

    Supports two authentication methods:
    1. Bearer token (JWT) via Authorization header
    2. API key via X-API-Key header

    Returns the User object or raises 401.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Try API key first
    if x_api_key:
        api_key_obj = (
            db.query(APIKey)
            .filter(APIKey.key == x_api_key, APIKey.is_active == True)
            .first()
        )
        if api_key_obj:
            user = db.query(User).filter(User.id == api_key_obj.user_id).first()
            if user and user.is_active:
                api_key_obj.last_used_at = datetime.now(timezone.utc)
                db.commit()
                return user
        raise credentials_exception

    # Try Bearer token
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise credentials_exception

        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
            user_id: int = payload.get("sub")
            if user_id is None:
                raise credentials_exception
        except JWTError:
            raise credentials_exception

        user = db.query(User).filter(User.id == user_id).first()
        if user is None or not user.is_active:
            raise credentials_exception
        return user

    raise credentials_exception


def require_tier(minimum_tier: str):
    """Create a FastAPI dependency that requires a minimum subscription tier.

    Args:
        minimum_tier: One of "free", "pro", "enterprise".

    Returns:
        A FastAPI dependency function.
    """
    tier_order = {"free": 0, "pro": 1, "enterprise": 2}

    async def _check_tier(
        current_user: User = Depends(get_current_user),
    ) -> User:
        user_level = tier_order.get(current_user.tier, -1)
        required_level = tier_order.get(minimum_tier, 999)
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This endpoint requires '{minimum_tier}' tier or higher. Your tier: '{current_user.tier}'.",
            )
        return current_user

    return _check_tier
