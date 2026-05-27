import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ_PROJETO))

from application.servico_contas_estrategicas import (  # noqa: E402
    ServicoContasEstrategicas,
)


CIDADES_ALVO = [
    {"cidade": "Betim", "estado": "Minas Gerais"},
    {"cidade": "Contagem", "estado": "Minas Gerais"},
    {"cidade": "Belo Horizonte", "estado": "Minas Gerais"},
    {"cidade": "Guarulhos", "estado": "São Paulo"},
    {"cidade": "Campinas", "estado": "São Paulo"},
    {"cidade": "Jundiaí", "estado": "São Paulo"},
    {"cidade": "Sorocaba", "estado": "São Paulo"},
]


def main():
    print("🏢 Iniciando busca de contas estratégicas...")

    servico = ServicoContasEstrategicas()

    resultado = servico.processar_contas_estrategicas(
        cidades_alvo=CIDADES_ALVO,
        limite_por_empresa_cidade=5,
    )

    print("🎯 Processamento finalizado.")
    print(f"Empresas base: {resultado['empresas_base']}")
    print(f"Buscas executadas: {resultado['buscas_executadas']}")
    print(f"Leads estratégicos salvos: {resultado['leads_estrategicos']}")
    print("Arquivo atualizado: data/leads_prospectados.csv")


if __name__ == "__main__":
    main()