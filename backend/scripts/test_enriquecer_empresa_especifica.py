import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from application.servico_enriquecimento_cnpj import ServicoEnriquecimentoCNPJ  # noqa: E402


def main() -> None:
    servico = ServicoEnriquecimentoCNPJ()

    nome_empresa = "Ambev"
    uf = "SP"

    print(f"Testando enriquecimento específico: {nome_empresa} / {uf}")
    print("-" * 80)

    resultado = servico.enriquecer_lead_por_nome(
        nome_empresa=nome_empresa,
        uf=uf,
        limite_busca=5,
    )

    if not resultado:
        print("Nenhum enriquecimento aplicado.")
        print("Possíveis causas:")
        print("- o lead não existe no banco com esse nome exato;")
        print("- o Brasil.IO não retornou candidato compatível;")
        print("- o token do Brasil.IO não está configurado;")
        print("- o banco está vazio.")
        return

    print("Enriquecimento aplicado:")
    print("CNPJ:", resultado.get("cnpj"))
    print("Razão social:", resultado.get("razao_social"))
    print("Nome fantasia:", resultado.get("nome_fantasia"))
    print("CNAE:", resultado.get("cnae"))
    print("Situação:", resultado.get("situacao_cadastral"))
    print("Origem:", resultado.get("origem"))


if __name__ == "__main__":
    main()
