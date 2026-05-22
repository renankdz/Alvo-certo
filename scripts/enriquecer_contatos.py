import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ_PROJETO))

from application.servico_enriquecimento_leads import (  # noqa: E402
    ServicoEnriquecimentoLeads,
)


def main():
    print("🚀 Iniciando enriquecimento de contatos...")

    servico = ServicoEnriquecimentoLeads()
    resultado = servico.enriquecer_leads_salvos(limite=30)

    print("🎯 Enriquecimento finalizado.")
    print(f"Candidatos analisados: {resultado['candidatos']}")
    print(f"Sites descobertos: {resultado['site_descoberto']}")
    print(f"Leads enriquecidos: {resultado['enriquecidos']}")
    print(f"Sem site: {resultado['sem_site']}")
    print(f"Sem contato encontrado: {resultado['sem_contato']}")
    print(f"Erros: {resultado['erros']}")


if __name__ == "__main__":
    main()