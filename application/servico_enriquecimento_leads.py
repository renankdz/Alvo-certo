from adapters.csv_lead_repository import CSVLeadRepository
from adapters.site_busca_adapter import SiteBuscaAdapter
from adapters.site_contato_adapter import SiteContatoAdapter
from domain.entities import LeadIndustria


class ServicoEnriquecimentoLeads:
    def __init__(
        self,
        lead_repository: CSVLeadRepository | None = None,
        site_busca_adapter: SiteBuscaAdapter | None = None,
        site_contato_adapter: SiteContatoAdapter | None = None,
    ):
        self.lead_repository = lead_repository or CSVLeadRepository()
        self.site_busca_adapter = site_busca_adapter or SiteBuscaAdapter()
        self.site_contato_adapter = site_contato_adapter or SiteContatoAdapter()

    def enriquecer_leads_salvos(self, limite: int = 10) -> dict:
        leads = self.lead_repository.listar_leads()
        candidatos = self._selecionar_candidatos(leads)
        candidatos = candidatos[:limite]

        enriquecidos = 0
        site_descoberto = 0
        sem_site = 0
        sem_contato = 0
        erros = 0

        for lead in candidatos:
            try:
                site = lead.site

                if not site:
                    site = self.site_busca_adapter.descobrir_site_provavel(
                        lead.nome_empresa
                    )

                    if site:
                        site_descoberto += 1

                if not site:
                    sem_site += 1
                    continue

                contatos = self.site_contato_adapter.extrair_contatos(site)

                email = contatos.get("email", "")
                telefone = contatos.get("telefone", "")
                site_normalizado = contatos.get("site", site)

                atualizado = self.lead_repository.atualizar_contatos(
                    nome_empresa=lead.nome_empresa,
                    email=email,
                    telefone=telefone,
                    site=site_normalizado,
                )

                if atualizado and (email or telefone or site_normalizado):
                    enriquecidos += 1

                if not email and not telefone:
                    sem_contato += 1

            except Exception:
                erros += 1

        return {
            "candidatos": len(candidatos),
            "enriquecidos": enriquecidos,
            "site_descoberto": site_descoberto,
            "sem_site": sem_site,
            "sem_contato": sem_contato,
            "erros": erros,
        }

    def _selecionar_candidatos(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        candidatos = []

        for lead in leads:
            if lead.email and lead.telefone:
                continue

            candidatos.append(lead)

        candidatos.sort(
            key=lambda lead: (
                bool(lead.site),
                lead.score_oportunidade,
            ),
            reverse=True,
        )

        return candidatos