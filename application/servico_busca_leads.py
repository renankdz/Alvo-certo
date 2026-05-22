from adapters.csv_lead_repository import CSVLeadRepository
from adapters.osm_adapter import OSMAdapter
from domain.entities import LeadIndustria


class ServicoBuscaLeads:
    def __init__(
        self,
        osm_adapter: OSMAdapter | None = None,
        lead_repository: CSVLeadRepository | None = None,
    ):
        self.osm_adapter = osm_adapter or OSMAdapter()
        self.lead_repository = lead_repository or CSVLeadRepository()

    def buscar_e_salvar(
        self,
        cidade: str,
        estado: str,
        segmentos: list[str],
        limite_por_segmento: int = 10,
    ) -> list[LeadIndustria]:
        leads_encontrados = []

        for segmento in segmentos:
            cidade_query = f"{cidade}, {estado}, Brasil"

            resultados = self.osm_adapter.buscar_empresas_por_cidade(
                cidade=cidade_query,
                categoria=segmento,
                limite=limite_por_segmento,
            )

            for item in resultados:
                lead = self._normalizar_resultado_osm(
                    item=item,
                    cidade=cidade,
                    estado=estado,
                    segmento=segmento,
                )
                leads_encontrados.append(lead)

        leads_encontrados = self._remover_duplicados(leads_encontrados)
        self.lead_repository.salvar_leads(leads_encontrados)

        return leads_encontrados

    def listar_salvos(self) -> list[LeadIndustria]:
        return self.lead_repository.listar_leads()

    def atualizar_status_lead(self, nome_empresa: str, novo_status: str) -> bool:
        return self.lead_repository.atualizar_status(
            nome_empresa=nome_empresa,
            novo_status=novo_status,
        )

    def _normalizar_resultado_osm(
        self,
        item,
        cidade: str,
        estado: str,
        segmento: str,
    ) -> LeadIndustria:
        nome_empresa = self._pegar_campo(
            item,
            "nome_empresa",
            "nome",
            "name",
            default="Empresa sem nome",
        )

        latitude = self._pegar_campo(item, "latitude", "lat", default=0)
        longitude = self._pegar_campo(item, "longitude", "lon", "lng", default=0)

        endereco = self._pegar_campo(
            item,
            "endereco",
            "detalhes",
            "display_name",
            default="",
        )

        telefone = self._pegar_campo(
            item,
            "telefone",
            "phone",
            "contact:phone",
            default="",
        )

        email = self._pegar_campo(
            item,
            "email",
            "contact:email",
            default="",
        )

        site = self._pegar_campo(
            item,
            "site",
            "website",
            "contact:website",
            "url",
            default="",
        )

        score = self._pegar_campo(
            item,
            "score_oportunidade",
            default=None,
        )

        if score is None:
            score = self._calcular_score(
                segmento=segmento,
                endereco=str(endereco),
                telefone=str(telefone),
                email=str(email),
                site=str(site),
            )

        return LeadIndustria(
            nome_empresa=str(nome_empresa),
            segmento=segmento,
            cidade=cidade.upper().strip(),
            estado=estado.upper().strip(),
            latitude=float(latitude),
            longitude=float(longitude),
            endereco=str(endereco),
            telefone=str(telefone),
            email=str(email),
            site=str(site),
            fonte=self._pegar_campo(item, "fonte", default="OpenStreetMap"),
            status=self._pegar_campo(item, "status", default="Novo"),
            score_oportunidade=float(score),
            probabilidade_fechar=float(score) / 100,
            detalhes=str(endereco),
        )

    def _pegar_campo(self, item, *nomes, default=None):
        for nome in nomes:
            if isinstance(item, dict) and nome in item:
                return item[nome]

            if hasattr(item, nome):
                return getattr(item, nome)

        return default

    def _calcular_score(
        self,
        segmento: str,
        endereco: str,
        telefone: str,
        email: str,
        site: str,
    ) -> float:
        score = 35.0

        texto = f"{segmento} {endereco}".upper()

        palavras_fortes = [
            "INDUSTRIA",
            "INDÚSTRIA",
            "FABRICA",
            "FÁBRICA",
            "DISTRIBUIDORA",
            "LOGISTICA",
            "LOGÍSTICA",
            "TRANSPORTADORA",
            "ALIMENTOS",
            "BEBIDAS",
            "EMBALAGENS",
            "ARMAZENAGEM",
            "ATACADO",
        ]

        for palavra in palavras_fortes:
            if palavra in texto:
                score += 7

        if email:
            score += 18

        if telefone:
            score += 12

        if site:
            score += 10

        if endereco:
            score += 6

        return min(score, 100.0)

    def _remover_duplicados(self, leads: list[LeadIndustria]) -> list[LeadIndustria]:
        vistos = set()
        unicos = []

        for lead in leads:
            chave = (
                lead.nome_empresa.strip().upper(),
                round(lead.latitude, 5),
                round(lead.longitude, 5),
            )

            if chave in vistos:
                continue

            vistos.add(chave)
            unicos.append(lead)

        return unicos