"""JWT token generation and validation."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

import jwt

from backend.app.config import settings


ALGORITHM = "HS256"
SECRET_KEY = settings.secret_key
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.refresh_token_expire_days


class TokenPayload:
    """JWT token payload structure."""

    def __init__(
        self,
        sub: int,
        email: str,
        role_id: Optional[int] = None,
        permissions: Optional[list] = None,
    ):
        self.sub = sub  # user_id
        self.email = email
        self.role_id = role_id
        self.permissions = permissions or []
        self.iat = datetime.now(timezone.utc)
        self.exp = None


def create_access_token(
    user_id: int,
    email: str,
    role_id: Optional[int] = None,
    permissions: Optional[list] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a short-lived access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode = {
        "sub": str(user_id),
        "email": email,
        "role_id": role_id,
        "permissions": permissions or [],
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": int(expire.timestamp()),
    }
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_refresh_token(
    user_id: int, expires_delta: Optional[timedelta] = None
) -> str:
    """Create a long-lived refresh token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": int(expire.timestamp()),
    }
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Dict[str, Any]:
    """Verify and decode a JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token expired")
    except jwt.InvalidTokenError as e:
        raise ValueError(f"Invalid token: {str(e)}")


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate an access token."""
    try:
        payload = verify_token(token)
        if payload.get("type") == "refresh":
            raise ValueError("Expected access token, got refresh token")
        return payload
    except ValueError:
        return None


def decode_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a refresh token."""
    try:
        payload = verify_token(token)
        if payload.get("type") != "refresh":
            raise ValueError("Expected refresh token")
        return payload
    except ValueError:
        return None


def is_token_expired(exp_field) -> bool:
    """Check if token expiration timestamp has passed. Accepts int timestamp or ISO string."""
    try:
        if isinstance(exp_field, int):
            return int(datetime.now(timezone.utc).timestamp()) >= exp_field
        exp = datetime.fromisoformat(str(exp_field))
        return datetime.now(timezone.utc) >= exp
    except (ValueError, TypeError):
        return True
