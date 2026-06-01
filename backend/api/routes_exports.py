"""Export routes for CSV lead exports."""

from typing import Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.app.models import User
from backend.security.dependencies import require_permission
from backend.security.export import export_leads_csv

router = APIRouter(prefix="/exports", tags=["exports"])


class ExportFiltersModel(BaseModel):
    status: Optional[str] = None
    cidade: Optional[str] = None


@router.post("/leads", response_class=FileResponse)
def export_leads(
    filters: Optional[ExportFiltersModel] = Body(default=None),
    user: User = require_permission("export:csv"),
) -> FileResponse:
    """Export filtered leads to CSV for authorized users."""
    try:
        filters_dict: Dict[str, str] = (
            filters.dict(exclude_none=True) if filters else {}
        )
        file_path = export_leads_csv(user, filters_dict)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    return FileResponse(
        path=file_path, media_type="text/csv", filename=file_path.split("\\")[-1]
    )
