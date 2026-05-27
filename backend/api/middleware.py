"""Middleware and dependency injection for JWT authentication."""

from typing import Optional
from fastapi import HTTPException, Header

from backend.security.jwt_utils import decode_access_token


async def get_current_user(
    authorization: Optional[str] = Header(None, alias="Authorization"),
) -> dict:
    """Extract and validate JWT token from Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401, detail="Missing or invalid Authorization header"
        )

    token = authorization.split(" ", 1)[1]
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return {
        "id": payload.get("sub"),
        "email": payload.get("email"),
        "role_id": payload.get("role_id"),
        "permissions": payload.get("permissions", []),
    }


async def require_permission(required_permission: str):
    """Factory for permission-checking dependencies."""

    async def check_permission(user: dict = Header(..., alias="X-User")) -> dict:
        permissions = user.get("permissions", [])
        if required_permission not in permissions:
            raise HTTPException(status_code=403, detail="Permission denied")
        return user

    return check_permission
