import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ_PROJETO))

from application.servico_importacao_enriquecimento import (  # noqa: E402
    ServicoImportacaoEnriquecimento,
)


def main():
    print("📥 Importando enriquecimento manual...")

    servico = ServicoImportacaoEnriquecimento()
    resultado = servico.importar()

    print("🎯 Importação finalizada.")
    print(f"Linhas lidas: {resultado['linhas_lidas']}")
    print(f"Leads atualizados: {resultado['atualizados']}")
    print(f"Leads criados: {resultado['criados']}")
    print(f"Linhas ignoradas: {resultado['ignorados']}")


if __name__ == "__main__":
    main()