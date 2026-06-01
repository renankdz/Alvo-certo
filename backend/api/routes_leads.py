"""Lead management routes backed by the current local lead repository."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from adapters.csv_lead_repository import CSVLeadRepository
from backend.app.application.servico_qualificacao_leads import ServicoQualificacaoLeads
from backend.app.models import User
from backend.security.dependencies import get_current_active_user, require_permission
from domain.entities import LeadIndustria

router = APIRouter(prefix="/leads", tags=["leads"])


class LeadResponse(BaseModel):
    id: str
    nome_empresa: str
    segmento: str
    cidade: str
    estado: str
    cnpj: str = ""
    razao_social: str = ""
    nome_fantasia: str = ""
    cnae: str = ""
    porte: str = ""
    situacao_cadastral: str = ""
    telefone: str = ""
    email: str = ""
    site: str = ""
    endereco: str = ""
    score_final: float
    prioridade: str
    qualidade_contato: str
    status: str
    fonte: str
    motivos: list[str] = []


class LeadListResponse(BaseModel):
    total: int
    items: list[LeadResponse]


class LeadCreateRequest(BaseModel):
    nome_empresa: str
    segmento: str
    cidade: str
    estado: str
    latitude: float = 0.0
    longitude: float = 0.0
    endereco: str = ""
    telefone: str = ""
    email: str = ""
    site: str = ""
    cnpj: str = ""
    razao_social: str = ""
    nome_fantasia: str = ""
    cnae: str = ""
    porte: str = ""
    situacao_cadastral: str = ""
    origem: str = "OpenStreetMap"
    fonte: str = "OpenStreetMap"
    status: str = "Novo"
    score_oportunidade: float = 0.0
    score_prioridade: float = 0.0
    probabilidade_fechar: float = 0.0
    detalhes: str = ""
    data_prospeccao: str = ""
    origem_enriquecimento: str = ""
    observacoes_comerciais: str = ""


class StatusUpdateRequest(BaseModel):
    status: str


def _repo() -> CSVLeadRepository:
    return CSVLeadRepository(
        caminho_csv="backend/data/leads_prospectados.csv",
        caminho_db="backend/data/alvo_certo.db",
    )


def _lead_response(repo: CSVLeadRepository, lead: LeadIndustria) -> LeadResponse:
    qualificador = ServicoQualificacaoLeads()
    resultado = qualificador.qualificar_empresa(lead)
    motivos = resultado.motivos + resultado.penalidades
    score = max(float(lead.score_oportunidade or 0), float(resultado.score_final))

    return LeadResponse(
        id=repo.obter_id_publico(lead),
        nome_empresa=lead.nome_empresa,
        segmento=lead.segmento,
        cidade=lead.cidade,
        estado=lead.estado,
        cnpj=lead.cnpj,
        razao_social=lead.razao_social,
        nome_fantasia=lead.nome_fantasia,
        cnae=lead.cnae,
        porte=lead.porte,
        situacao_cadastral=lead.situacao_cadastral,
        telefone=lead.telefone,
        email=lead.email,
        site=lead.site,
        endereco=lead.endereco,
        score_final=score,
        prioridade=qualificador.classificar_prioridade(score),
        qualidade_contato=_qualidade_contato(lead),
        status=lead.status,
        fonte=lead.fonte,
        motivos=motivos,
    )


def _qualidade_contato(lead: LeadIndustria) -> str:
    tem_email = bool(str(lead.email or "").strip())
    tem_telefone = bool(str(lead.telefone or "").strip())
    tem_site = bool(str(lead.site or "").strip())

    if tem_email and tem_telefone:
        return "E-mail + telefone"
    if tem_email:
        return "E-mail"
    if tem_telefone:
        return "Telefone"
    if tem_site:
        return "Site"
    return "Sem contato"


@router.get("/", response_model=LeadListResponse)
def list_leads(
    status: Optional[str] = None,
    cidade: Optional[str] = None,
    estado: Optional[str] = None,
    segmento: Optional[str] = None,
    prioridade_minima: Optional[float] = Query(default=None, ge=0, le=100),
    com_contato: Optional[bool] = None,
    com_cnpj: Optional[bool] = None,
    limite: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    repo = _repo()
    leads = repo.listar_filtrado(
        status=status,
        cidade=cidade,
        estado=estado,
        segmento=segmento,
        prioridade_minima=prioridade_minima,
        com_contato=com_contato,
        com_cnpj=com_cnpj,
        limite=limite,
        offset=offset,
    )

    return LeadListResponse(
        total=len(leads),
        items=[_lead_response(repo, lead) for lead in leads],
    )


@router.post("/", response_model=LeadResponse, status_code=201)
def create_lead(request: LeadCreateRequest):
    repo = _repo()
    lead = LeadIndustria(**request.dict())
    repo.salvar_leads([lead])
    return _lead_response(repo, lead)


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: str):
    repo = _repo()
    lead = repo.obter_por_id(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    return _lead_response(repo, lead)


@router.patch("/{lead_id}/status", response_model=LeadResponse)
def update_lead_status(
    lead_id: str,
    request: StatusUpdateRequest,
    current_user: User = require_permission("leads:update"),
):
    repo = _repo()
    if not repo.atualizar_status_por_id(lead_id, request.status):
        raise HTTPException(status_code=404, detail="Lead not found")

    lead = repo.obter_por_id(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    return _lead_response(repo, lead)
