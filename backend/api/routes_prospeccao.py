from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from backend.app.application.prospecting_pipeline import ProspectingPipeline
from backend.app.domain import ProspectingFilters
from backend.app.models import User
from backend.security.dependencies import get_current_active_user, require_permission

router = APIRouter(prefix="/prospection", tags=["prospection"])


class ProspectLeadResponse(BaseModel):
    nome_empresa: str
    segmento: str
    cidade: str
    estado: str
    score: float
    prioridade: str
    cnpj: str = ""
    cnae: str = ""
    porte: str = ""
    situacao_cadastral: str = ""
    telefone: str = ""
    email: str = ""
    site: str = ""
    origem: str = ""


@router.get("/", response_model=list[ProspectLeadResponse])
def prospects(
    current_user: User = require_permission("prospection:run"),
    uf: str = Query(..., min_length=2, max_length=2),
    cidade: str = Query(..., min_length=2),
    segmento: Optional[str] = None,
    limite: int = Query(default=20, ge=1, le=100),
    score_minimo: int = Query(default=40, ge=0, le=100),
):
    filters = ProspectingFilters(
        uf=uf.strip().upper(),
        municipio=cidade.strip(),
        termo=segmento or "industria",
        limite=limite,
        score_minimo=score_minimo,
    )

    pipeline = ProspectingPipeline()
    leads = pipeline.execute(filters)

    return [
        ProspectLeadResponse(
            nome_empresa=lead.company.legal_name,
            segmento=lead.segment,
            cidade=lead.company.address.city,
            estado=lead.company.address.state,
            score=float(lead.score.value if lead.score else 0),
            prioridade=lead.score.priority.value if lead.score else "",
            cnpj=lead.company.cnpj.value,
            cnae=lead.company.main_cnae,
            porte=lead.company.size,
            situacao_cadastral=lead.company.registration_status.value,
            telefone=lead.company.phone_from_registry,
            email=lead.primary_email,
            site=lead.website,
            origem=lead.company.source,
        )
        for lead in leads
    ]
