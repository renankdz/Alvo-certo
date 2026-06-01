from typing import Dict, Any
from backend.app.adapters.postgres_repository import PostgreSQLRepository
from backend.app.models import User


def export_leads_csv(user: User, filters: Dict[str, Any]) -> str:
    """Export leads to CSV for an authenticated user; returns path to file."""
    repo = PostgreSQLRepository()
    user_id = user.id if user else None

    file_path = repo.export_leads_csv(user_id=user_id, filters=filters)
    return file_path
