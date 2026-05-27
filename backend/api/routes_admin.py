"""Admin management routes."""

from fastapi import APIRouter

from backend.app.db import DATABASE_URL

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "database": "configured" if DATABASE_URL else "missing",
    }
