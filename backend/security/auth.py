"""Authentication helpers and rate limiting."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
import json

from backend.app.models import User, RefreshToken, LoginAttempt, Role
from backend.security.password import hash_password, verify_password


MAX_LOGIN_ATTEMPTS = 5
LOGIN_ATTEMPT_WINDOW_MINUTES = 15
LOCKOUT_DURATION_MINUTES = 30


def check_rate_limit(email: str, session) -> Tuple[bool, Optional[str]]:
    """Check if user has exceeded login attempts."""
    window_start = datetime.now(timezone.utc) - timedelta(
        minutes=LOGIN_ATTEMPT_WINDOW_MINUTES
    )
    failed_attempts = (
        session.query(LoginAttempt)
        .filter(
            LoginAttempt.email == email,
            LoginAttempt.success == False,
            LoginAttempt.created_at >= window_start,
        )
        .count()
    )

    if failed_attempts >= MAX_LOGIN_ATTEMPTS:
        lockout_until = window_start + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
        return (
            False,
            f"Too many failed attempts. Try again after {lockout_until.strftime('%H:%M UTC')}",
        )

    return True, None


def record_login_attempt(
    email: str,
    success: bool,
    user_id: Optional[int],
    ip_address: Optional[str],
    user_agent: Optional[str],
    failure_reason: Optional[str],
    session,
) -> None:
    """Record a login attempt in the database."""
    attempt = LoginAttempt(
        email=email,
        success=success,
        user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        failure_reason=failure_reason,
    )
    session.add(attempt)
    session.commit()


def authenticate_user(
    email: str,
    password: str,
    ip_address: Optional[str],
    user_agent: Optional[str],
    session,
) -> Tuple[Optional[User], Optional[str]]:
    """Authenticate user and return user object or error message."""
    # Check rate limit
    can_attempt, rate_limit_msg = check_rate_limit(email, session)
    if not can_attempt:
        record_login_attempt(
            email, False, None, ip_address, user_agent, rate_limit_msg, session
        )
        return None, rate_limit_msg

    # Find user
    user = session.query(User).filter(User.email == email).one_or_none()
    if not user:
        record_login_attempt(
            email, False, None, ip_address, user_agent, "User not found", session
        )
        return None, "Invalid email or password"

    if not user.is_active:
        record_login_attempt(
            email, False, user.id, ip_address, user_agent, "User inactive", session
        )
        return None, "User account is inactive"

    # Verify password
    if not verify_password(password, user.password_hash):
        record_login_attempt(
            email, False, user.id, ip_address, user_agent, "Invalid password", session
        )
        return None, "Invalid email or password"

    # Success
    user.last_login_at = datetime.now(timezone.utc)
    session.commit()
    record_login_attempt(email, True, user.id, ip_address, user_agent, None, session)
    return user, None


def get_user_permissions(user: User, session) -> list[str]:
    """Get list of permissions for a user based on their role."""
    if not user.role_id:
        return []

    role = session.query(Role).filter(Role.id == user.role_id).one_or_none()
    if not role or not role.permissions:
        return []

    try:
        return json.loads(role.permissions)
    except (json.JSONDecodeError, TypeError):
        return []


def has_permission(user: User, permission: str, session) -> bool:
    """Check if user has a specific permission."""
    permissions = get_user_permissions(user, session)
    return permission in permissions


def create_or_update_refresh_token(
    user_id: int,
    token_hash: str,
    ip_address: Optional[str],
    user_agent: Optional[str],
    session,
) -> RefreshToken:
    """Create or update refresh token record."""
    # Revoke old tokens for this user (optional: keep last 3)
    old_tokens = (
        session.query(RefreshToken)
        .filter(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .order_by(RefreshToken.created_at.desc())
        .offset(2)
        .all()
    )

    for old_token in old_tokens:
        old_token.revoked_at = datetime.now(timezone.utc)

    refresh_token = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    session.add(refresh_token)
    session.commit()
    return refresh_token


def revoke_refresh_token(token_hash: str, session) -> bool:
    """Revoke a refresh token."""
    token = (
        session.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .one_or_none()
    )
    if token:
        token.revoked_at = datetime.now(timezone.utc)
        session.commit()
        return True
    return False


def is_refresh_token_valid(token_hash: str, session) -> bool:
    """Check if a refresh token is still valid."""
    token = (
        session.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
        )
        .one_or_none()
    )
    if not token:
        return False
    return token.expires_at > datetime.now(timezone.utc)
