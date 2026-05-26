import sqlite3
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

from adapters.brasil_io_cnpj_adapter import BrasilIOCNPJAdapter


class ServicoEnriquecimentoCNPJ:
    def __init__(
        self,
        caminho_db: str = "data/alvo_certo.db",
        brasil_io_adapter: Optional[BrasilIOCNPJAdapter] = None,
    ) -> None:
        self.caminho_db = Path(caminho_db)
        self.brasil_io_adapter = brasil_io_adapter or BrasilIOCNPJAdapter()

    def enriquecer_leads_sem_cnpj(
        self,
        limite_leads: int = 10,
        limite_busca_por_lead: int = 5,
    ) -> List[Dict[str, Any]]:
        self._garantir_banco_existe()
        self._garantir_colunas_enriquecimento()

        leads = self._listar_leads_sem_cnpj(limite=limite_leads)
        resultados = []

        for lead in leads:
            nome_empresa = lead.get("nome_empresa", "")
            estado = lead.get("estado", "")

            resultado = self.enriquecer_lead_por_nome(
                nome_empresa=nome_empresa,
                uf=estado,
                limite_busca=limite_busca_por_lead,
            )

            resultados.append(
                {
                    "lead": nome_empresa,
                    "estado": estado,
                    "enriquecido": resultado is not None,
                    "dados": resultado,
                }
            )

        return resultados

    def enriquecer_lead_por_nome(
        self,
        nome_empresa: str,
        uf: str = "",
        limite_busca: int = 5,
    ) -> Optional[Dict[str, Any]]:
        self._garantir_banco_existe()
        self._garantir_colunas_enriquecimento()

        nome_empresa = str(nome_empresa).strip()
        uf = str(uf).strip().upper()

        if not nome_empresa:
            return None

        candidatos = self.brasil_io_adapter.buscar_empresas(
            termo=nome_empresa,
            uf=uf,
            limite=limite_busca,
        )

        if not candidatos:
            return None

        melhor = self._selecionar_melhor_candidato(
            nome_referencia=nome_empresa,
            candidatos=candidatos,
        )

        if not melhor:
            return None

        atualizado = self._atualizar_lead_com_cnpj(
            nome_empresa=nome_empresa,
            dados=melhor,
        )

        if not atualizado:
            return None

        return melhor

    def enriquecer_por_cnpj(
        self,
        nome_empresa: str,
        cnpj: str,
    ) -> Optional[Dict[str, Any]]:
        self._garantir_banco_existe()
        self._garantir_colunas_enriquecimento()

        dados = self.brasil_io_adapter.buscar_por_cnpj(cnpj)

        if not dados:
            return None

        atualizado = self._atualizar_lead_com_cnpj(
            nome_empresa=nome_empresa,
            dados=dados,
        )

        if not atualizado:
            return None

        return dados

    def _listar_leads_sem_cnpj(self, limite: int) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.caminho_db) as conn:
            conn.row_factory = sqlite3.Row

            cursor = conn.execute(
                """
                SELECT
                    nome_empresa,
                    cidade,
                    estado,
                    segmento,
                    telefone,
                    email,
                    site,
                    cnpj
                FROM leads
                WHERE cnpj IS NULL
                   OR TRIM(cnpj) = ''
                ORDER BY score_prioridade DESC, nome_empresa ASC
                LIMIT ?
                """,
                (int(limite),),
            )

            return [dict(linha) for linha in cursor.fetchall()]

    def _atualizar_lead_com_cnpj(
        self,
        nome_empresa: str,
        dados: Dict[str, Any],
    ) -> bool:
        cnpj = dados.get("cnpj", "")
        razao_social = dados.get("razao_social", "")
        nome_fantasia = dados.get("nome_fantasia", "")
        cnae = dados.get("cnae", "")
        porte = dados.get("porte", "")
        situacao_cadastral = dados.get("situacao_cadastral", "")
        origem_enriquecimento = dados.get("origem_enriquecimento", "Brasil.IO")

        observacoes = self._montar_observacao_enriquecimento(dados)

        with sqlite3.connect(self.caminho_db) as conn:
            cursor = conn.execute(
                """
                UPDATE leads
                SET
                    cnpj = ?,
                    razao_social = ?,
                    nome_fantasia = ?,
                    cnae = ?,
                    porte = ?,
                    situacao_cadastral = ?,
                    origem_enriquecimento = ?,
                    observacoes_comerciais = ?
                WHERE LOWER(TRIM(nome_empresa)) = LOWER(TRIM(?))
                   OR LOWER(TRIM(razao_social)) = LOWER(TRIM(?))
                   OR LOWER(TRIM(nome_fantasia)) = LOWER(TRIM(?))
                """,
                (
                    cnpj,
                    razao_social,
                    nome_fantasia,
                    cnae,
                    porte,
                    situacao_cadastral,
                    origem_enriquecimento,
                    observacoes,
                    nome_empresa,
                    nome_empresa,
                    nome_empresa,
                ),
            )

            conn.commit()

            return cursor.rowcount > 0

    def _selecionar_melhor_candidato(
        self,
        nome_referencia: str,
        candidatos: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        if not candidatos:
            return None

        nome_ref_norm = self._normalizar_texto(nome_referencia)

        melhor_candidato = None
        melhor_score = -1

        for candidato in candidatos:
            nomes = [
                candidato.get("nome_empresa", ""),
                candidato.get("razao_social", ""),
                candidato.get("nome_fantasia", ""),
                candidato.get("empresa", ""),
                candidato.get("nome", ""),
            ]

            score = 0

            for nome in nomes:
                nome_norm = self._normalizar_texto(nome)

                if not nome_norm:
                    continue

                if nome_norm == nome_ref_norm:
                    score += 100

                if nome_ref_norm in nome_norm:
                    score += 60

                if nome_norm in nome_ref_norm:
                    score += 40

                palavras_ref = set(nome_ref_norm.split())
                palavras_nome = set(nome_norm.split())
                intersecao = palavras_ref.intersection(palavras_nome)

                score += len(intersecao) * 10

            if candidato.get("cnpj"):
                score += 20

            if candidato.get("situacao_cadastral", "").upper() == "ATIVA":
                score += 15

            if score > melhor_score:
                melhor_score = score
                melhor_candidato = candidato

        if melhor_score < 20:
            return None

        return melhor_candidato

    def _montar_observacao_enriquecimento(self, dados: Dict[str, Any]) -> str:
        partes = []

        if dados.get("origem"):
            partes.append(f"Origem: {dados.get('origem')}")

        if dados.get("municipio"):
            partes.append(f"Município: {dados.get('municipio')}")

        if dados.get("uf"):
            partes.append(f"UF: {dados.get('uf')}")

        if dados.get("cnae"):
            partes.append(f"CNAE: {dados.get('cnae')}")

        return " | ".join(partes)

    def _garantir_colunas_enriquecimento(self) -> None:
        colunas = {
            "cnpj": "TEXT DEFAULT ''",
            "razao_social": "TEXT DEFAULT ''",
            "nome_fantasia": "TEXT DEFAULT ''",
            "cnae": "TEXT DEFAULT ''",
            "porte": "TEXT DEFAULT ''",
            "situacao_cadastral": "TEXT DEFAULT ''",
            "origem_enriquecimento": "TEXT DEFAULT ''",
            "observacoes_comerciais": "TEXT DEFAULT ''",
        }

        with sqlite3.connect(self.caminho_db) as conn:
            colunas_existentes = self._obter_colunas(conn, "leads")

            for coluna, definicao in colunas.items():
                if coluna not in colunas_existentes:
                    conn.execute(
                        f"ALTER TABLE leads ADD COLUMN {coluna} {definicao}"
                    )

            conn.commit()

    def _obter_colunas(
        self,
        conn: sqlite3.Connection,
        tabela: str,
    ) -> set[str]:
        cursor = conn.execute(f"PRAGMA table_info({tabela})")
        return {linha[1] for linha in cursor.fetchall()}

    def _garantir_banco_existe(self) -> None:
        if not self.caminho_db.exists():
            raise FileNotFoundError(
                f"Banco não encontrado: {self.caminho_db}. "
                "Rode o app ou a migração SQLite antes do enriquecimento."
            )

    def _normalizar_texto(self, texto: str) -> str:
        texto = str(texto or "").strip().lower()
        texto = unicodedata.normalize("NFKD", texto)

        texto = "".join(
            caractere
            for caractere in texto
            if not unicodedata.combining(caractere)
        )

        caracteres_remover = [".", ",", "-", "/", "\\", "(", ")", "'", '"']
        for caractere in caracteres_remover:
            texto = texto.replace(caractere, " ")

        texto = " ".join(texto.split())

        return texto