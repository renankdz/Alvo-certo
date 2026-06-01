"""Analytics routes."""

from collections import Counter

from fastapi import APIRouter, Depends

from adapters.csv_lead_repository import CSVLeadRepository
from backend.app.models import User
from backend.security.dependencies import require_permission

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _repo() -> CSVLeadRepository:
    return CSVLeadRepository(
        caminho_csv="backend/data/leads_prospectados.csv",
        caminho_db="backend/data/alvo_certo.db",
    )


@router.get("/overview")
def overview(current_user: User = require_permission("analytics:view")):
    leads = _repo().listar_leads()
    total = len(leads)
    com_cnpj = sum(1 for lead in leads if str(lead.cnpj or "").strip())
    com_email = sum(1 for lead in leads if str(lead.email or "").strip())
    com_telefone = sum(1 for lead in leads if str(lead.telefone or "").strip())
    com_site = sum(1 for lead in leads if str(lead.site or "").strip())
    score_medio = (
        sum(float(lead.score_oportunidade or 0) for lead in leads) / total
        if total
        else 0
    )

    return {
        "total_leads": total,
        "leads_prioritarios": sum(
            1 for lead in leads if float(lead.score_oportunidade or 0) >= 80
        ),
        "com_cnpj": com_cnpj,
        "com_email": com_email,
        "com_telefone": com_telefone,
        "com_site": com_site,
        "taxa_enriquecimento": round(
            ((com_email + com_telefone + com_site) / max(total, 1)) * 100,
            2,
        ),
        "score_medio": round(score_medio, 2),
    }


@router.get("/funnel")
def funnel(current_user: User = require_permission("analytics:view")):
    leads = _repo().listar_leads()
    return _contagem([lead.status or "Sem status" for lead in leads])


@router.get("/by-city")
def by_city(current_user: User = require_permission("analytics:view")):
    leads = _repo().listar_leads()
    return _contagem([lead.cidade or "Sem cidade" for lead in leads])


@router.get("/by-segment")
def by_segment(current_user: User = require_permission("analytics:view")):
    leads = _repo().listar_leads()
    return _contagem([lead.segmento or "Sem segmento" for lead in leads])


def _contagem(valores: list[str]) -> list[dict[str, object]]:
    contador = Counter(valores)
    return [{"name": nome, "total": total} for nome, total in contador.most_common()]
