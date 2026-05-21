# application/use_cases/engine_cotacao.py
from domain.entities import SolicitacaoCotacao
from application.interfaces import RegraRegiaoRepository


class CotacaoEngine:
    """Caso de uso responsável por processar e calcular o valor final do frete."""

    def __init__(self, repositorio_regras: RegraRegiaoRepository):
        self.repositorio_regras = repositorio_regras

    def calcular_frete(self, solicitacao: SolicitacaoCotacao) -> dict:
        # 1. Busca as regras ("manhas") das regiões envolvidas
        regra_origem = self.repositorio_regras.buscar_por_regiao(
            solicitacao.origem_regiao
        )
        regra_destino = self.repositorio_regras.buscar_por_regiao(
            solicitacao.destino_regiao
        )

        # 2. Cálculo do Peso Cubado (padrão do mercado de transportes: 1m³ = 300kg)
        peso_cubado = solicitacao.carga.volume_m3 * 300
        peso_calculo = max(solicitacao.carga.peso_kg, peso_cubado)

        # 3. Cálculo do Frete Peso Base (Exemplo: R$ 0.50 por kg base)
        frete_base = peso_calculo * 0.50

        # 4. Aplicação das Taxas Adicionais das Regiões ("Manhas")
        taxa_coleta = regra_origem.taxa_coleta
        taxa_entrega = regra_destino.taxa_entrega

        # 5. Adicional de Ad Valorem (Seguro da Carga: Ex: 0.1% do valor da mercadoria)
        ad_valorem = solicitacao.carga.valor_mercadoria * 0.001

        # 6. Cálculo Subtotal e Aplicação de Urgência
        subtotal = frete_base + taxa_coleta + taxa_entrega + ad_valorem

        multiplicador_urgencia = max(
            regra_origem.multiplicador_urgencia, regra_destino.multiplicador_urgencia
        )
        if solicitacao.urgente:
            total = subtotal * multiplicador_urgencia
        else:
            total = subtotal

        return {
            "id_solicitacao": solicitacao.id_solicitacao,
            "peso_considerado_kg": peso_calculo,
            "frete_base": round(frete_base, 2),
            "taxas_regiao": round(taxa_coleta + taxa_entrega, 2),
            "seguro_ad_valorem": round(ad_valorem, 2),
            "valor_total_frete": round(total, 2),
            "restricoes_aplicadas": list(
                set(regra_origem.restricoes + regra_destino.restricoes)
            ),
        }
