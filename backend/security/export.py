from typing import Dict, Any, Optional
from backend.app.adapters.postgres_repository import PostgreSQLRepository
from .permissions import require_permission


@require_permission("export:csv")
def export_leads_csv(user: dict, filters: Dict[str, Any]) -> str:
    """Export leads to CSV if user has permission; returns path to file."""
    repo = PostgreSQLRepository()
    user_id = user.get("id") if user else None

    # repository handles query and audit
    file_path = repo.export_leads_csv(user_id=user_id, filters=filters)
    return file_path
