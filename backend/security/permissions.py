"""Permissions and role checks."""

from functools import wraps
from typing import Callable


def has_permission(user: dict, permission: str) -> bool:
    if not user:
        return False

    # new style: explicit permissions list from JWT or DB
    perms = user.get("permissions") or []
    if isinstance(perms, str):
        perms = [p.strip() for p in perms.split(",") if p.strip()]
    if permission in perms:
        return True

    # backward-compat: check roles list (legacy)
    roles = user.get("roles", [])
    if isinstance(roles, str):
        roles = [r.strip() for r in roles.split(",") if r.strip()]
    return permission in roles


def require_permission(permission: str) -> Callable:
    """Decorator to require a permission for a function that receives a `user` as first arg.

    Usage:
        @require_permission('export:csv')
        def export_csv(user, ...):
            ...
    """

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(user, *args, **kwargs):
            if not has_permission(user, permission):
                raise PermissionError("Permission denied")
            return fn(user, *args, **kwargs)

        return wrapper

    return decorator
