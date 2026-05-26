import os
import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from adapters.brasil_io_cnpj_adapter import BrasilIOCNPJAdapter  # noqa: E402


def main() -> None:
    adapter = BrasilIOCNPJAdapter()

    print("Testando Brasil.IO CNPJ Adapter...")
    print("Token configurado:", bool(os.getenv("BRASIL_IO_TOKEN")))
    print("-" * 80)

    empresas = adapter.buscar_empresas(
        termo="AMBEV",
        uf="SP",
        limite=5,
    )

    if not empresas:
        print("Nenhuma empresa retornada.")
        print("Erro:", adapter.ultimo_erro)
        return

    print(f"Empresas encontradas: {len(empresas)}")

    for empresa in empresas:
        print("-" * 80)
        print("CNPJ:", empresa.get("cnpj"))
        print("Razão social:", empresa.get("razao_social"))
        print("Nome fantasia:", empresa.get("nome_fantasia"))
        print("Município:", empresa.get("municipio"))
        print("UF:", empresa.get("uf"))
        print("CNAE:", empresa.get("cnae"))
        print("Situação:", empresa.get("situacao_cadastral"))
        print("Origem:", empresa.get("origem"))


if __name__ == "__main__":
    main()
