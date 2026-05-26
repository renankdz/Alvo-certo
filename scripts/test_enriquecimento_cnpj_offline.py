import sqlite3
import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from application.servico_enriquecimento_cnpj import ServicoEnriquecimentoCNPJ  # noqa: E402


class FakeBrasilIOAdapter:
    ultimo_erro = ""

    def buscar_empresas(self, termo: str = "", uf: str = "", limite: int = 50):
        return [
            {
                "cnpj": "00000000000191",
                "razao_social": f"{termo.upper()} TESTE LTDA",
                "nome_fantasia": termo,
                "nome_empresa": termo,
                "empresa": termo,
                "municipio": "São Paulo",
                "cidade": "São Paulo",
                "uf": uf or "SP",
                "estado": uf or "SP",
                "cnae": "4930202",
                "porte": "Grande",
                "situacao_cadastral": "ATIVA",
                "origem": "Teste Offline",
                "fonte": "Teste Offline",
                "origem_enriquecimento": "Teste Offline",
            }
        ]

    def buscar_por_cnpj(self, cnpj: str):
        return {
            "cnpj": cnpj,
            "razao_social": "EMPRESA TESTE LTDA",
            "nome_fantasia": "Empresa Teste",
            "municipio": "São Paulo",
            "uf": "SP",
            "cnae": "4930202",
            "porte": "Grande",
            "situacao_cadastral": "ATIVA",
            "origem": "Teste Offline",
            "fonte": "Teste Offline",
            "origem_enriquecimento": "Teste Offline",
        }


def buscar_primeiro_lead_sem_cnpj():
    with sqlite3.connect("data/alvo_certo.db") as conn:
        conn.row_factory = sqlite3.Row

        cursor = conn.execute(
            """
            SELECT nome_empresa, estado
            FROM leads
            WHERE cnpj IS NULL
               OR TRIM(cnpj) = ''
            ORDER BY nome_empresa ASC
            LIMIT 1
            """
        )

        linha = cursor.fetchone()

        if not linha:
            return None

        return dict(linha)


def main() -> None:
    lead = buscar_primeiro_lead_sem_cnpj()

    if not lead:
        print("Nenhum lead sem CNPJ encontrado para testar.")
        return

    nome_empresa = lead["nome_empresa"]
    uf = lead["estado"]

    print("Testando enriquecimento OFFLINE")
    print("Lead:", nome_empresa)
    print("UF:", uf)
    print("-" * 80)

    servico = ServicoEnriquecimentoCNPJ(brasil_io_adapter=FakeBrasilIOAdapter())  # type: ignore

    resultado = servico.enriquecer_lead_por_nome(
        nome_empresa=nome_empresa,
        uf=uf,
        limite_busca=1,
    )

    if not resultado:
        print("Falha no enriquecimento offline.")
        return

    print("Enriquecimento offline aplicado:")
    print("CNPJ:", resultado.get("cnpj"))
    print("Razão social:", resultado.get("razao_social"))
    print("CNAE:", resultado.get("cnae"))
    print("Situação:", resultado.get("situacao_cadastral"))
    print("Origem:", resultado.get("origem"))


if __name__ == "__main__":
    main()
