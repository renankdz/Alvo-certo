import csv
from pathlib import Path

from adapters.csv_lead_repository import CSVLeadRepository
from domain.entities import LeadIndustria


class ServicoImportacaoEnriquecimento:
    def __init__(
        self,
        caminho_enriquecimento: str = "data/enriquecimento_manual.csv",
        lead_repository: CSVLeadRepository | None = None,
    ):
        self.caminho_enriquecimento = Path(caminho_enriquecimento)
        self.lead_repository = lead_repository or CSVLeadRepository()

    def importar(self) -> dict:
        if not self.caminho_enriquecimento.exists():
            raise FileNotFoundError(
                f"Arquivo não encontrado: {self.caminho_enriquecimento}"
            )

        linhas = self._carregar_linhas()

        atualizados = 0
        criados = 0
        ignorados = 0

        novos_leads = []

        for linha in linhas:
            nome_empresa = linha.get("nome_empresa", "").strip()

            if not nome_empresa:
                ignorados += 1
                continue

            atualizado = self.lead_repository.atualizar_dados_enriquecidos(
                nome_empresa=nome_empresa,
                cnpj=linha.get("cnpj", ""),
                razao_social=linha.get("razao_social", ""),
                nome_fantasia=linha.get("nome_fantasia", ""),
                telefone=linha.get("telefone", ""),
                email=linha.get("email", ""),
                site=linha.get("site", ""),
                cnae=linha.get("cnae", ""),
                porte=linha.get("porte", ""),
                situacao_cadastral=linha.get("situacao_cadastral", ""),
                origem_enriquecimento=linha.get("origem_enriquecimento", ""),
                observacoes_comerciais=linha.get("observacoes_comerciais", ""),
            )

            if atualizado:
                atualizados += 1
                continue

            lead = self._criar_lead_manual(linha)
            novos_leads.append(lead)
            criados += 1

        if novos_leads:
            self.lead_repository.salvar_leads(novos_leads)

        return {
            "linhas_lidas": len(linhas),
            "atualizados": atualizados,
            "criados": criados,
            "ignorados": ignorados,
        }

    def _carregar_linhas(self) -> list[dict]:
        linhas = []

        with open(self.caminho_enriquecimento, "r", encoding="utf-8-sig") as arquivo:
            reader = csv.DictReader(arquivo)

            for linha in reader:
                linhas.append(
                    {
                        chave: str(valor or "").strip()
                        for chave, valor in linha.items()
                    }
                )

        return linhas

    def _criar_lead_manual(self, linha: dict) -> LeadIndustria:
        score = 50.0

        if linha.get("cnpj"):
            score += 10

        if linha.get("email"):
            score += 18

        if linha.get("telefone"):
            score += 12

        if linha.get("site"):
            score += 10

        if linha.get("situacao_cadastral", "").upper() == "ATIVA":
            score += 5

        score = min(score, 100.0)

        return LeadIndustria(
            nome_empresa=linha.get("nome_empresa", ""),
            segmento="Lead enriquecido manualmente",
            cidade="",
            estado="",
            latitude=0.0,
            longitude=0.0,
            endereco="",
            telefone=linha.get("telefone", ""),
            email=linha.get("email", ""),
            site=linha.get("site", ""),
            cnpj=linha.get("cnpj", ""),
            razao_social=linha.get("razao_social", ""),
            nome_fantasia=linha.get("nome_fantasia", ""),
            cnae=linha.get("cnae", ""),
            porte=linha.get("porte", ""),
            situacao_cadastral=linha.get("situacao_cadastral", ""),
            origem_enriquecimento=linha.get("origem_enriquecimento", ""),
            observacoes_comerciais=linha.get("observacoes_comerciais", ""),
            fonte="Importação Manual",
            status="Novo",
            score_oportunidade=score,
            probabilidade_fechar=score / 100,
            detalhes=linha.get("observacoes_comerciais", ""),
        )