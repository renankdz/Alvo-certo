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
        self._pontuar_cnpj_matriz = self._pontuar_cnpj_matriz

    def _pontuar_cnpj_matriz(self, cnpj: str) -> int:
        cnpj_limpo = "".join(caractere for caractere in str(cnpj) if caractere.isdigit())

        if len(cnpj_limpo) != 14:
            return 0

        ordem_estabelecimento = cnpj_limpo[8:12]

        if ordem_estabelecimento == "0001":
            return 35

        try:
            ordem_numero = int(ordem_estabelecimento)
        except ValueError:
            return 0

        if ordem_numero <= 10:
            return 10

        return 0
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

            try:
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
                        "erro": "",
                        "dados": resultado,
                    }
                )

            except RuntimeError as erro:
                resultados.append(
                    {
                        "lead": nome_empresa,
                        "estado": estado,
                        "enriquecido": False,
                        "erro": str(erro),
                        "dados": None,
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

        nome_empresa = str(nome_empresa or "").strip()
        uf = str(uf or "").strip().upper()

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
            colunas = self._obter_colunas(conn, "leads")

            coluna_score = self._descobrir_coluna_score(colunas)

            colunas_select = [
                "nome_empresa",
                "cidade",
                "estado",
                "segmento",
            ]

            for coluna_opcional in ["telefone", "email", "site", "cnpj"]:
                if coluna_opcional in colunas:
                    colunas_select.append(coluna_opcional)

            select_sql = ", ".join(colunas_select)

            where_cnpj = "1 = 1"
            if "cnpj" in colunas:
                where_cnpj = "(cnpj IS NULL OR TRIM(cnpj) = '')"

            order_sql = "nome_empresa ASC"
            if coluna_score:
                order_sql = f"{coluna_score} DESC, nome_empresa ASC"

            sql = f"""
                SELECT {select_sql}
                FROM leads
                WHERE {where_cnpj}
                ORDER BY {order_sql}
                LIMIT ?
            """

            cursor = conn.execute(sql, (int(limite),))

            return [dict(linha) for linha in cursor.fetchall()]

    def _atualizar_lead_com_cnpj(
        self,
        nome_empresa: str,
        dados: Dict[str, Any],
    ) -> bool:
        self._garantir_colunas_enriquecimento()

        cnpj = dados.get("cnpj", "")
        razao_social = dados.get("razao_social", "")
        nome_fantasia = dados.get("nome_fantasia", "")
        cnae = dados.get("cnae", "")
        porte = dados.get("porte", "")
        situacao_cadastral = dados.get("situacao_cadastral", "")
        origem_enriquecimento = dados.get("origem_enriquecimento", "Brasil.IO")
        observacoes = self._montar_observacao_enriquecimento(dados)

        with sqlite3.connect(self.caminho_db) as conn:
            colunas = self._obter_colunas(conn, "leads")

            campos_update = []
            valores = []

            valores_por_coluna = {
                "cnpj": cnpj,
                "razao_social": razao_social,
                "nome_fantasia": nome_fantasia,
                "cnae": cnae,
                "porte": porte,
                "situacao_cadastral": situacao_cadastral,
                "origem_enriquecimento": origem_enriquecimento,
                "observacoes_comerciais": observacoes,
            }

            for coluna, valor in valores_por_coluna.items():
                if coluna in colunas:
                    campos_update.append(f"{coluna} = ?")
                    valores.append(valor)

            if not campos_update:
                return False

            where_partes = ["LOWER(TRIM(nome_empresa)) = LOWER(TRIM(?))"]
            valores.append(nome_empresa)

            if "razao_social" in colunas:
                where_partes.append("LOWER(TRIM(razao_social)) = LOWER(TRIM(?))")
                valores.append(nome_empresa)

            if "nome_fantasia" in colunas:
                where_partes.append("LOWER(TRIM(nome_fantasia)) = LOWER(TRIM(?))")
                valores.append(nome_empresa)

            sql = f"""
                UPDATE leads
                SET {", ".join(campos_update)}
                WHERE {" OR ".join(where_partes)}
            """

            cursor = conn.execute(sql, valores)
            conn.commit()

            return cursor.rowcount > 0

    def _selecionar_melhor_candidato(
        self,
        nome_referencia: str,
        candidatos: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        nome_ref_norm = self._normalizar_texto(nome_referencia)

        melhor_candidato = None
        melhor_score = -999

        for candidato in candidatos:
            nomes = [
                candidato.get("nome_empresa", ""),
                candidato.get("razao_social", ""),
                candidato.get("nome_fantasia", ""),
                candidato.get("empresa", ""),
                candidato.get("nome", ""),
            ]

            texto_candidato = self._normalizar_texto(
                " ".join(nomes or "")
            )

            score = 0

            for nome in nomes:
                nome_norm = self._normalizar_texto(nome)

                if not nome_norm:
                    continue

                if nome_norm == nome_ref_norm:
                    score += 120

                if nome_ref_norm in nome_norm:
                    score += 70

                if nome_norm in nome_ref_norm:
                    score += 40

                palavras_ref = set(nome_ref_norm.split())
                palavras_nome = set(nome_norm.split())
                interseccao = palavras_ref.intersection(palavras_nome)

                score += len(interseccao) * 12

            # Bônus: características de empresa comercial/industrial real
            termos_empresa = [
                "s a",
                "sa",
                "ltda",
                "eireli",
                "industria",
                "industrial",
                "bebidas",
                "alimentos",
                "comercio",
                "logistica",
                "transportes",
                "fabrica",
                "fabricacao",
                "brasil",
            ]

            for termo in termos_empresa:
                if termo in texto_candidato:
                    score += 15

            # Penalidade: entidades que normalmente não são alvo comercial B2B
            termos_ruins = [
                "associacao",
                "associacao dos moradores",
                "moradores",
                "bairro",
                "igreja",
                "templo",
                "sindicato",
                "partido",
                "condominio",
                "escola",
                "instituto",
                "ong",
                "fundacao",
                "clube",
            ]

            for termo in termos_ruins:
                if termo in texto_candidato:
                    score -= 80

            cnpj = candidato.get("cnpj", "")

            if cnpj:
                score += self._pontuar_cnpj_matriz(cnpj)

            situacao = str(candidato.get("situacao_cadastral", "")).upper()

            if situacao == "ATIVA":
                score += 20

            razao_social = self._normalizar_texto(
                candidato.get("razao_social", "")
            )

            # Caso específico comum: holding/empresa principal com nome + Brasil
            if nome_ref_norm in razao_social and "brasil" in razao_social:
                score += 30

            candidato["_score_match"] = score

            if score > melhor_score:
                melhor_score = score
                melhor_candidato = candidato

        if melhor_score < 20:
            return None

        return melhor_candidato

    def new_method(self, palavras_ref, palavras_nome):
        interseccao = palavras_ref.intersection(palavras_nome)
        return interseccao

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
        colunas_necessarias = {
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

            for coluna, definicao in colunas_necessarias.items():
                if coluna not in colunas_existentes:
                    conn.execute(f"ALTER TABLE leads ADD COLUMN {coluna} {definicao}")

            conn.commit()

    def _descobrir_coluna_score(self, colunas: set[str]) -> str:
        if "score_prioridade" in colunas:
            return "score_prioridade"

        if "score_oportunidade" in colunas:
            return "score_oportunidade"

        if "probabilidade_fechar" in colunas:
            return "probabilidade_fechar"

        return ""

    def _obter_colunas(
        self,
        conn: sqlite3.Connection,
        tabela: str,
    ) -> set[str]:
        cursor = conn.execute(f"PRAGMA table_info({tabela})")
        return {linha[1] for linha in cursor.fetchall()}

    def _garantir_banco_existe(self) -> None:
        if not self.caminho_db.exists():
            raise FileNotFoundError(f"Banco não encontrado: {self.caminho_db}")

    def _normalizar_texto(self, texto: str) -> str:
        texto = str(texto or "").strip().lower()
        texto = unicodedata.normalize("NFKD", texto)

        texto = "".join(
            caractere for caractere in texto if not unicodedata.combining(caractere)
        )

        for caractere in [".", ",", "-", "/", "\\", "(", ")", "'", '"']:
            texto = texto.replace(caractere, " ")

        return " ".join(texto.split())
