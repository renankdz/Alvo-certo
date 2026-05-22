import sys
import time
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ_PROJETO))

from application.servico_busca_leads import ServicoBuscaLeads  # noqa: E402


CIDADES_ALVO = [
    {"cidade": "Contagem", "estado": "Minas Gerais"},
    {"cidade": "Betim", "estado": "Minas Gerais"},
    {"cidade": "Guarulhos", "estado": "São Paulo"},
    {"cidade": "Campinas", "estado": "São Paulo"},
]

SEGMENTOS_ALVO = [
    "indústria de alimentos",
    "bebidas",
    "embalagens",
    "transportadora",
    "distribuidora",
    "fábrica",
]


def main():
    print("🚀 Iniciando prospecção automática...")

    servico = ServicoBuscaLeads()
    total = 0

    for local in CIDADES_ALVO:
        cidade = local["cidade"]
        estado = local["estado"]

        print(f"\n📍 Buscando em {cidade}/{estado}...")

        leads = servico.buscar_e_salvar(
            cidade=cidade,
            estado=estado,
            segmentos=SEGMENTOS_ALVO,
            limite_por_segmento=10,
        )

        total += len(leads)

        print(f"✅ {len(leads)} lead(s) encontrados em {cidade}/{estado}.")

        time.sleep(1.2)

    print("\n🎯 Prospecção finalizada.")
    print(f"📦 Total encontrado nesta execução: {total}")
    print("📁 Arquivo salvo em: data/leads_prospectados.csv")


if __name__ == "__main__":
    main()