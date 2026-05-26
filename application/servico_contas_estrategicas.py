import csv
import time
from pathlib import Path

from adapters.csv_lead_repository import CSVLeadRepository
from adapters.osm_adapter import OSMAdapter
from domain.entities import LeadIndustria


class ServicoContasEstrategicas:
    def __init__(
        self,
        caminho_empresas: str = "data/empresas_estrategicas.csv",
        osm_adapter: OSMAdapter | None = None,
        lead_repository: CSVLeadRepository | None = None,
    ):
        self.caminho_empresas = Path(caminho_empresas)
        self.osm_adapter = osm_adapter or OSMAdapter()
        self.lead_repository = lead_repository or CSVLeadRepository()

    def processar_contas_estrategicas(
        self,
        cidades_alvo: list[dict],
        limite_por_empresa_cidade: int = 5,
    ) -> dict:
        empresas = self._carregar_empresas_estrategicas()

        leads_estrategicos = []
        total_buscas = 0

        for empresa in empresas:
            empresa_mae = empresa["empresa_mae"]

            for local in cidades_alvo:
                cidade = local["cidade"]
                estado = local["estado"]
                cidade_query = f"{cidade}, {estado}, Brasil"

                total_buscas += 1

                resultados = self.osm_adapter.buscar_empresas_por_cidade( # type: ignore
                    cidade=cidade_query,
                    categoria=empresa_mae,
                    limite=limite_por_empresa_cidade,
                )

                for resultado in resultados:
                    lead = self._converter_para_lead_estrategico(
                        resultado=resultado,
                        empresa=empresa,
                        cidade=cidade,
                        estado=estado,
                    )

                    leads_estrategicos.append(lead)

                time.sleep(1.2)

        leads_estrategicos = self._remover_duplicados(leads_estrategicos)
        self.lead_repository.salvar_leads(leads_estrategicos)

        return {
            "empresas_base": len(empresas),
            "buscas_executadas": total_buscas,
            "leads_estrategicos": len(leads_estrategicos),
        }

    def _carregar_empresas_estrategicas(self) -> list[dict]:
        if not self.caminho_empresas.exists():
            raise FileNotFoundError(
                f"Arquivo não encontrado: {self.caminho_empresas}"
            )

        empresas = []

        with open(self.caminho_empresas, "r", encoding="utf-8-sig") as arquivo:
            reader = csv.DictReader(arquivo)

            for linha in reader:
                empresa_mae = str(linha.get("empresa_mae", "")).strip()

                if not empresa_mae:
                    continue

                empresas.append(
                    {
                        "empresa_mae": empresa_mae,
                        "segmento": str(linha.get("segmento", "")).strip(),
                        "potencial_logistico": str(
                            linha.get("potencial_logistico", "")
                        ).strip(),
                        "observacoes": str(linha.get("observacoes", "")).strip(),
                    }
                )

        return empresas

    def _converter_para_lead_estrategico(
        self,
        resultado: LeadIndustria,
        empresa: dict,
        cidade: str,
        estado: str,
    ) -> LeadIndustria:
        score = self._calcular_score_estrategico(resultado, empresa)

        empresa_mae = empresa["empresa_mae"]
        segmento = empresa.get("segmento", "")

        detalhes = (
            f"Conta estratégica: {empresa_mae}. "
            f"Unidade encontrada: {resultado.nome_empresa}. "
            f"Potencial logístico: {empresa.get('potencial_logistico', '')}. "
            f"Observações: {empresa.get('observacoes', '')}. "
            f"Endereço: {resultado.endereco or resultado.detalhes}"
        )

        return LeadIndustria(
            nome_empresa=resultado.nome_empresa,
            segmento=f"Conta estratégica - {segmento}",
            cidade=cidade.upper().strip(),
            estado=estado.upper().strip(),
            latitude=resultado.latitude,
            longitude=resultado.longitude,
            endereco=resultado.endereco,
            telefone=resultado.telefone,
            email=resultado.email,
            site=resultado.site,
            fonte=f"Conta Estratégica / {resultado.fonte}",
            status="Novo",
            score_oportunidade=score,
            probabilidade_fechar=score / 100,
            detalhes=detalhes,
        )

    def _calcular_score_estrategico(
        self,
        resultado: LeadIndustria,
        empresa: dict,
    ) -> float:
        score = 55.0

        potencial = empresa.get("potencial_logistico", "").upper()

        if potencial == "ALTO":
            score += 20
        elif potencial == "MÉDIO" or potencial == "MEDIO":
            score += 10

        if resultado.site:
            score += 10

        if resultado.telefone:
            score += 10

        if resultado.email:
            score += 15

        if resultado.endereco:
            score += 5

        nome = resultado.nome_empresa.upper()
        empresa_mae = empresa["empresa_mae"].upper()

        if empresa_mae in nome:
            score += 10

        return min(score, 100.0)

    def _remover_duplicados(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        vistos = set()
        unicos = []

        for lead in leads:
            chave = (
                lead.nome_empresa.upper().strip(),
                round(lead.latitude, 5),
                round(lead.longitude, 5),
            )

            if chave in vistos:
                continue

            vistos.add(chave)
            unicos.append(lead)

        return unicos