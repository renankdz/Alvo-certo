"""Authentication routes for login, logout, and token refresh."""

from typing import Optional
import hashlib

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.models import User
from backend.security.auth import (
    authenticate_user,
    get_user_permissions,
    create_or_update_refresh_token,
    revoke_refresh_token,
    is_refresh_token_valid,
)
from backend.security.jwt_utils import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: int
    name: str
    email: str
    role_id: Optional[int]
    permissions: list[str]


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


@router.post("/login", response_model=LoginResponse)
def login(
    request: LoginRequest,
    x_forwarded_for: Optional[str] = Header(None),
    user_agent: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    """Authenticate user and return access + refresh tokens."""
    ip_address = x_forwarded_for.split(",")[0].strip() if x_forwarded_for else None

    user, error = authenticate_user(
        email=request.email,
        password=request.password,
        ip_address=ip_address,
        user_agent=user_agent,
        session=db,
    )

    if error:
        raise HTTPException(status_code=401, detail=error)

    permissions = get_user_permissions(user, db)

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        role_id=user.role_id,
        permissions=permissions,
    )
    refresh_token_str = create_refresh_token(user_id=user.id)
    refresh_token_hash = hashlib.sha256(refresh_token_str.encode()).hexdigest()

    create_or_update_refresh_token(
        user_id=user.id,
        token_hash=refresh_token_hash,
        ip_address=ip_address,
        user_agent=user_agent,
        session=db,
    )

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token_str,
        user_id=user.id,
        name=user.name,
        email=user.email,
        role_id=user.role_id,
        permissions=permissions,
    )


@router.post("/refresh")
def refresh_access_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    """Generate a new access token using a valid refresh token."""
    try:
        payload = decode_refresh_token(request.refresh_token)
        if not payload:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    token_hash = hashlib.sha256(request.refresh_token.encode()).hexdigest()
    if not is_refresh_token_valid(token_hash, db):
        raise HTTPException(
            status_code=401, detail="Refresh token is revoked or expired"
        )

    user = db.query(User).filter(User.id == user_id).one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    permissions = get_user_permissions(user, db)
    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        role_id=user.role_id,
        permissions=permissions,
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
def logout(
    request: LogoutRequest,
    db: Session = Depends(get_db),
):
    """Logout user by revoking refresh token."""
    if not request.refresh_token:
        raise HTTPException(status_code=400, detail="Refresh token required")

    token_hash = hashlib.sha256(request.refresh_token.encode()).hexdigest()
    if not revoke_refresh_token(token_hash, db):
        raise HTTPException(
            status_code=401, detail="Token not found or already revoked"
        )

    return {"message": "Logged out successfully"}
