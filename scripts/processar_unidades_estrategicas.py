import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ_PROJETO))

from application.servico_unidades_estrategicas import (  # noqa: E402
    ServicoUnidadesEstrategicas,
)


def main():
    print("🏢 Iniciando processamento de unidades estratégicas...")

    servico = ServicoUnidadesEstrategicas()

    resultado = servico.processar_unidades_estrategicas()

    print("🎯 Processamento finalizado.")
    print(f"Unidades base: {resultado['unidades_base']}")
    print(f"Leads estratégicos salvos: {resultado['leads_salvos']}")
    print(f"Criadas manualmente: {resultado['criadas_manualmente']}")
    print("Arquivo atualizado: data/leads_prospectados.csv")


if __name__ == "__main__":
    main()