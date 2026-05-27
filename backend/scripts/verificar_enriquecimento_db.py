import sqlite3
from pathlib import Path


CAMINHO_DB = Path("data/alvo_certo.db")


def obter_colunas(conn: sqlite3.Connection) -> list[str]:
    cursor = conn.execute("PRAGMA table_info(leads)")
    return [linha[1] for linha in cursor.fetchall()]


def main() -> None:
    if not CAMINHO_DB.exists():
        print(f"Banco não encontrado: {CAMINHO_DB}")
        return

    with sqlite3.connect(CAMINHO_DB) as conn:
        conn.row_factory = sqlite3.Row

        colunas = obter_colunas(conn)

        print("Colunas da tabela leads:")
        for coluna in colunas:
            print("-", coluna)

        campos_desejados = [
            "nome_empresa",
            "cnpj",
            "razao_social",
            "nome_fantasia",
            "cnae",
            "porte",
            "situacao_cadastral",
            "origem_enriquecimento",
            "fonte",
        ]

        campos_existentes = [campo for campo in campos_desejados if campo in colunas]

        if "cnpj" not in colunas:
            print("\nA coluna cnpj ainda não existe.")
            return

        print("\nLeads enriquecidos:")

        cursor = conn.execute(
            f"""
            SELECT {", ".join(campos_existentes)}
            FROM leads
            WHERE cnpj IS NOT NULL
              AND TRIM(cnpj) != ''
            LIMIT 10
            """
        )

        linhas = cursor.fetchall()

        if not linhas:
            print("Nenhum lead enriquecido encontrado.")
            return

        for linha in linhas:
            print("-" * 80)
            for campo in campos_existentes:
                print(f"{campo}:", linha[campo])


if __name__ == "__main__":
    main()
