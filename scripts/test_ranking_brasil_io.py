import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from adapters.brasil_io_cnpj_adapter import BrasilIOCNPJAdapter  # noqa: E402
from application.servico_enriquecimento_cnpj import ServicoEnriquecimentoCNPJ  # noqa: E402


def main() -> None:
    adapter = BrasilIOCNPJAdapter()
    servico = ServicoEnriquecimentoCNPJ(brasil_io_adapter=adapter)

    termo = "AMBEV"
    uf = "SP"

    print(f"Testando ranking Brasil.IO para: {termo} / {uf}")
    print("-" * 80)

    candidatos = adapter.buscar_empresas(
        termo=termo,
        uf=uf,
        limite=10,
    )

    if not candidatos:
        print("Nenhum candidato retornado.")
        print("Erro:", adapter.ultimo_erro)
        return

    melhor = servico._selecionar_melhor_candidato(
        nome_referencia=termo,
        candidatos=candidatos,
    )

    print("Candidatos:")
    for candidato in sorted(
        candidatos,
        key=lambda item: item.get("_score_match", 0),
        reverse=True,
    ):
        print("-" * 80)
        print("Score:", candidato.get("_score_match"))
        print("CNPJ:", candidato.get("cnpj"))
        print("Razão social:", candidato.get("razao_social"))
        print("Nome fantasia:", candidato.get("nome_fantasia"))
        print("UF:", candidato.get("uf"))
        print("Origem:", candidato.get("origem"))

    print("=" * 80)
    print("Melhor candidato selecionado:")

    if not melhor:
        print("Nenhum candidato aprovado.")
        return

    print("Score:", melhor.get("_score_match"))
    print("CNPJ:", melhor.get("cnpj"))
    print("Razão social:", melhor.get("razao_social"))
    print("Nome fantasia:", melhor.get("nome_fantasia"))
    print("UF:", melhor.get("uf"))


if __name__ == "__main__":
    main()
