# adapters/gateways/excel_regra_repository.py
from application.interfaces import RegraRegiaoRepository
from domain.entities import RegraRegiao


class ExcelRegraRegiaoRepository(RegraRegiaoRepository):
    """Implementação do repositório que lê as regras simulando o Excel/Bsoft."""

    def __init__(self):
        # Simulando dados extraídos das planilhas Excel ou tabelas do Bsoft
        self._dados_mockados = {
            "SP_CAPITAL": RegraRegiao(
                "SP_CAPITAL",
                taxa_coleta=50.0,
                restricoes=["Restrição de Caminhões ZMRC"],
            ),
            "RJ_INTERIOR": RegraRegiao(
                "RJ_INTERIOR",
                taxa_entrega=120.0,
                multiplicador_urgencia=1.3,
                restricoes=["Área de Risco"],
            ),
            "MG_SUL": RegraRegiao("MG_SUL", taxa_entrega=40.0),
        }

    def buscar_por_regiao(self, nome_regiao: str) -> RegraRegiao:
        # Se a região não tiver regra cadastrada, retorna uma regra padrão sem taxas
        return self._dados_mockados.get(nome_regiao, RegraRegiao(regiao=nome_regiao))
