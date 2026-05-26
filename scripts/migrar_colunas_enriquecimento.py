import sqlite3
import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
CAMINHO_DB = RAIZ_PROJETO / "data" / "alvo_certo.db"


COLUNAS_NOVAS = {
    "cnpj": "TEXT DEFAULT ''",
    "razao_social": "TEXT DEFAULT ''",
    "nome_fantasia": "TEXT DEFAULT ''",
    "cnae": "TEXT DEFAULT ''",
    "porte": "TEXT DEFAULT ''",
    "situacao_cadastral": "TEXT DEFAULT ''",
    "origem_enriquecimento": "TEXT DEFAULT ''",
    "observacoes_comerciais": "TEXT DEFAULT ''",
}


def obter_colunas_existentes(conn: sqlite3.Connection, tabela: str) -> set[str]:
    cursor = conn.execute(f"PRAGMA table_info({tabela})")
    return {linha[1] for linha in cursor.fetchall()}


def main() -> None:
    if not CAMINHO_DB.exists():
        print(f"Banco não encontrado: {CAMINHO_DB}")
        sys.exit(1)

    with sqlite3.connect(CAMINHO_DB) as conn:
        colunas_existentes = obter_colunas_existentes(conn, "leads")

        for coluna, definicao in COLUNAS_NOVAS.items():
            if coluna not in colunas_existentes:
                sql = f"ALTER TABLE leads ADD COLUMN {coluna} {definicao}"
                conn.execute(sql)
                print(f"Coluna adicionada: {coluna}")
            else:
                print(f"Coluna já existe: {coluna}")

        conn.commit()

    print("Migração concluída.")


if __name__ == "__main__":
    main()
