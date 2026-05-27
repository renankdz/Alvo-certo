from typing import Any

from backend.app.domain import (
    Company,
    CompanyStatus,
    ContactType,
    GeoPoint,
    Lead,
    LeadContact,
    LeadPriority,
    LeadScore,
    LeadStatus,
    ProspectingFilters,
)
from backend.app.domain.value_objects import Address, Cnpj
from backend.app.application.lead_scoring import LeadScoringService
from backend.app.errors import ProviderUnavailableError

from adapters.osm_adapter import OSMAdapter


class ProspectingProvider:
    def __init__(self, adapter: OSMAdapter | None = None) -> None:
        self.adapter = adapter or OSMAdapter()

    def search(self, filters: ProspectingFilters) -> list[Lead]:
        if not filters.municipio or not filters.uf:
            raise ValueError("UF and municipio are required for prospecting")

        try:
            raw_results = self.adapter.buscar_empresas_por_cidade(
                cidade=filters.municipio,
                uf=filters.uf,
                segmento=filters.termo or "industria",
                raio_metros=15000,
                limite=filters.limite,
            )
        except Exception as exc:
            raise ProviderUnavailableError(
                f"Falha ao consultar o provedor de empresas: {exc}"
            ) from exc

        return [self._normalize_raw_lead(item, filters) for item in raw_results]

    def _normalize_raw_lead(self, item: Any, filters: ProspectingFilters) -> Lead:
        segmento = self._get_value(item, "segmento") or filters.termo or "industria"
        nome_empresa = self._get_value(item, "nome_empresa") or self._get_value(
            item, "nome"
        )
        cidade = self._get_value(item, "cidade") or filters.municipio
        estado = self._get_value(item, "estado") or filters.uf
        endereco = self._get_value(item, "endereco") or self._get_value(
            item, "display_name"
        )

        company = Company(
            cnpj=self._build_cnpj(self._get_value(item, "cnpj") or ""),
            legal_name=nome_empresa or "Empresa desconhecida",
            trade_name=self._get_value(item, "nome_fantasia") or nome_empresa or "",
            main_cnae=self._get_value(item, "cnae") or "",
            size=self._get_value(item, "porte") or "",
            registration_status=self._parse_registration_status(
                self._get_value(item, "situacao_cadastral")
            ),
            address=Address(
                street=endereco,
                city=cidade,
                state=estado,
            ),
            phone_from_registry=self._get_value(item, "telefone") or "",
            source=self._get_value(item, "fonte")
            or self._get_value(item, "origem")
            or "OpenStreetMap",
            raw_source_id=self._get_value(item, "osm_id")
            or self._get_value(item, "place_id")
            or "",
        )

        contacts: list[LeadContact] = []
        email = self._get_value(item, "email")
        telefone = self._get_value(item, "telefone")
        site = self._get_value(item, "site") or self._get_value(item, "website")

        if email:
            contacts.append(
                LeadContact(type=ContactType.EMAIL, value=email, source=company.source)
            )
        if telefone:
            contacts.append(
                LeadContact(
                    type=ContactType.PHONE, value=telefone, source=company.source
                )
            )
        if site:
            contacts.append(
                LeadContact(type=ContactType.WEBSITE, value=site, source=company.source)
            )

        lead = Lead(
            company=company,
            segment=segment,
            status=LeadStatus.NEW,
            contacts=contacts,
            geo_point=GeoPoint(
                latitude=float(self._get_value(item, "latitude") or 0.0),
                longitude=float(self._get_value(item, "longitude") or 0.0),
            ),
        )

        return lead

    def _get_value(self, item: Any, field_name: str) -> str:
        if item is None:
            return ""
        if isinstance(item, dict):
            return str(item.get(field_name, "") or "")
        if hasattr(item, field_name):
            return str(getattr(item, field_name, "") or "")
        return ""

    def _parse_registration_status(self, status: str) -> CompanyStatus:
        if not status:
            return CompanyStatus.UNKNOWN
        cleaned = status.strip().lower()
        if cleaned == "ativa":
            return CompanyStatus.ACTIVE
        if cleaned == "inativa":
            return CompanyStatus.INACTIVE
        return CompanyStatus.UNKNOWN

    def _build_cnpj(self, raw_cnpj: str) -> Cnpj:
        normalized = "".join(ch for ch in str(raw_cnpj or "") if ch.isdigit())
        if len(normalized) != 14:
            return Cnpj("")
        return Cnpj(normalized)


class ProspectingPipeline:
    def __init__(
        self,
        provider: ProspectingProvider | None = None,
        scoring_service: LeadScoringService | None = None,
    ) -> None:
        self.provider = provider or ProspectingProvider()
        self.scoring_service = scoring_service or LeadScoringService()

    def execute(self, filters: ProspectingFilters) -> list[Lead]:
        leads = self.provider.search(filters)
        for lead in leads:
            qualification = self.scoring_service.score_lead(lead)
            lead.score = LeadScore(
                value=int(qualification.score_final),
                priority=LeadPriority(
                    self.scoring_service.classificar_prioridade(
                        qualification.score_final
                    )
                ),
                reasons=qualification.motivos,
                penalties=qualification.penalidades,
            )

        filtered = [lead for lead in leads if lead.score.value >= filters.score_minimo]
        return sorted(filtered, key=lambda item: item.score.value, reverse=True)
