"""Admin management routes."""

from fastapi import APIRouter, Depends

from backend.app.db import DATABASE_URL
from backend.app.models import User
from backend.security.dependencies import require_permission

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/health")
def health(current_user: User = require_permission("admin:health")):
    return {
        "status": "ok",
        "database": "configured" if DATABASE_URL else "missing",
    }
