import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from application.servico_enriquecimento_cnpj import ServicoEnriquecimentoCNPJ  # noqa: E402


def main() -> None:
    servico = ServicoEnriquecimentoCNPJ()

    print("Testando enriquecimento CNPJ em leads sem CNPJ...")
    print("Limite: 5 leads")
    print("-" * 80)

    resultados = servico.enriquecer_leads_sem_cnpj(
        limite_leads=5,
        limite_busca_por_lead=5,
    )

    if not resultados:
        print("Nenhum lead sem CNPJ encontrado.")
        return

    for item in resultados:
        print("Lead:", item.get("lead"))
        print("Estado:", item.get("estado"))
        print("Enriquecido:", item.get("enriquecido"))

        if item.get("erro"):
            print("Erro:", item.get("erro"))

        dados = item.get("dados")

        if dados:
            print("CNPJ:", dados.get("cnpj"))
            print("Razão social:", dados.get("razao_social"))
            print("Nome fantasia:", dados.get("nome_fantasia"))
            print("CNAE:", dados.get("cnae"))
            print("Situação:", dados.get("situacao_cadastral"))
            print("Origem:", dados.get("origem"))

        print("-" * 80)


if __name__ == "__main__":
    main()
