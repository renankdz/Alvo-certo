# adapters/rob_minerador.py

import unicodedata
from typing import Any

import pandas as pd

from application.interfaces import RegraRegiaoRepository
from domain.entities import RegraRegiao


def normalizar_texto(valor: Any) -> str:
    if pd.isna(valor):
        return ""

    texto = str(valor).strip().upper()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", errors="ignore").decode("utf-8")

    texto = texto.replace("\n", " ")
    texto = texto.replace("\r", " ")
    texto = " ".join(texto.split())

    return texto


def limpar_regiao(valor: Any) -> str:
    texto = normalizar_texto(valor)

    if "/" in texto:
        texto = texto.split("/")[0].strip()

    return texto


def eh_sim(valor: Any) -> bool:
    texto = normalizar_texto(valor)
    return texto in {"SIM", "S", "TRUE", "1", "YES"}


def normalizar_valor_monetario(valor: Any) -> float:
    if pd.isna(valor):
        return 0.0

    if isinstance(valor, (int, float)):
        return float(valor)

    texto = str(valor).strip()
    texto = texto.replace("R$", "").replace(" ", "")

    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")

    try:
        return float(texto)
    except ValueError:
        return 0.0


class RobOMineradorExcel(RegraRegiaoRepository):
    def __init__(self, caminho_excel: str | None = None):
        self.caminho_excel = caminho_excel
        self._regras_aprendidas: dict[str, RegraRegiao] = {}

        if caminho_excel:
            self.minerar_planilha()
        else:
            self._carregar_dados_simulados_da_imagem()

    def minerar_planilha(self) -> None:
        try:
            df = self._carregar_planilha_tratada()

            for cidade, grupo in df.groupby("DESTINO"):
                valores_validos = grupo["VALOR_TABELA"].dropna()

                taxa_entrega_media = (
                    float(valores_validos.mean())
                    if not valores_validos.empty
                    else 0.0
                )

                total_emergencial = grupo["EMERGENCIAL"].apply(eh_sim).sum()
                total_nao_emergencial = len(grupo) - total_emergencial

                foi_emergencial = total_emergencial > total_nao_emergencial
                multiplicador = 1.25 if foi_emergencial else 1.0

                restricoes = []

                if grupo["QUIMICO"].apply(eh_sim).any():
                    restricoes.append("Exige licença para Produtos Químicos")

                cidade_limpa = limpar_regiao(cidade)

                self._regras_aprendidas[cidade_limpa] = RegraRegiao(
                    regiao=cidade_limpa,
                    taxa_entrega=round(taxa_entrega_media * 0.1, 2),
                    multiplicador_urgencia=multiplicador,
                    restricoes=restricoes,
                )

            print(
                f"🤖 Robô Minerador: Sucesso! "
                f"Aprendi com {len(df)} registros do Excel."
            )

        except Exception as erro:
            print(
                f"❌ Erro ao minerar planilha real: {erro}. "
                f"Usando dados de segurança."
            )
            self._carregar_dados_simulados_da_imagem()

    def _carregar_planilha_tratada(self) -> pd.DataFrame:
        planilhas = pd.read_excel(
            self.caminho_excel,
            sheet_name=None,
            header=None,
        )

        erros_por_aba = []

        for nome_aba, df_bruto in planilhas.items():
            try:
                df = self._extrair_tabela_da_aba(df_bruto)
                print(f"📄 Planilha reconhecida na aba: {nome_aba}")
                return df
            except Exception as erro:
                erros_por_aba.append(f"{nome_aba}: {erro}")

        raise ValueError(
            "Não consegui encontrar uma tabela válida em nenhuma aba do Excel. "
            f"Detalhes: {erros_por_aba}"
        )

    def _extrair_tabela_da_aba(self, df_bruto: pd.DataFrame) -> pd.DataFrame:
        for indice_linha in range(min(len(df_bruto), 30)):
            linha = df_bruto.iloc[indice_linha].tolist()
            colunas_candidatas = [
                normalizar_texto(coluna)
                for coluna in linha
            ]

            if not any(colunas_candidatas):
                continue

            df = df_bruto.iloc[indice_linha + 1:].copy()
            df.columns = colunas_candidatas

            df = df.dropna(how="all")
            df = df.loc[:, [coluna for coluna in df.columns if coluna]]

            df = self._padronizar_colunas(df)

            df = self._garantir_colunas_opcionais(df)

            if self._tem_colunas_minimas(df):
                return self._limpar_dataframe(df)

        #self._exibir_debug_primeiras_linhas(df_bruto)

        raise ValueError(
            "Cabeçalho não encontrado. "
            "Esperava pelo menos colunas equivalentes a ORIGEM, CIDADE DESTINO e VALOR TABELA."
        )

    def _padronizar_colunas(self, df: pd.DataFrame) -> pd.DataFrame:
        mapa_colunas = {
            "DATA": "DATA",

            "ORIGEM": "ORIGEM",
            "CIDADE ORIGEM": "ORIGEM",
            "ORIGEM/UF": "ORIGEM",
            "CIDADE ORIGEM/UF": "ORIGEM",

            "DESTINO": "DESTINO",
            "CIDADE DESTINO": "DESTINO",
            "CIDADE DE DESTINO": "DESTINO",
            "CIDADE_DE_DESTINO": "DESTINO",
            "MUNICIPIO DESTINO": "DESTINO",
            "MUNICIPIO DE DESTINO": "DESTINO",
            "DESTINO/UF": "DESTINO",
            "CIDADE DESTINO/UF": "DESTINO",

            "VALOR TABELA": "VALOR_TABELA",
            "VALOR DA TABELA": "VALOR_TABELA",
            "VALOR_TABELA": "VALOR_TABELA",
            "VALOR": "VALOR_TABELA",
            "VALOR FRETE": "VALOR_TABELA",
            "FRETE": "VALOR_TABELA",

            "QUIMICO": "QUIMICO",
            "QUÍMICO": "QUIMICO",
            "PRODUTO QUIMICO": "QUIMICO",
            "PRODUTO QUÍMICO": "QUIMICO",

            "EMERGENCIAL": "EMERGENCIAL",
            "URGENTE": "EMERGENCIAL",
            "URGENCIA": "EMERGENCIAL",
            "URGÊNCIA": "EMERGENCIAL",
        }

        colunas_renomeadas = {}

        for coluna in df.columns:
            coluna_normalizada = normalizar_texto(coluna)
            colunas_renomeadas[coluna] = mapa_colunas.get(
                coluna_normalizada,
                coluna_normalizada,
            )

        df = df.rename(columns=colunas_renomeadas)
        df = df.loc[:, ~df.columns.duplicated()]

        return df

    def _garantir_colunas_opcionais(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        if "QUIMICO" not in df.columns:
            df["QUIMICO"] = "NÃO"

        if "EMERGENCIAL" not in df.columns:
            df["EMERGENCIAL"] = "NÃO"

        return df

    def _tem_colunas_minimas(self, df: pd.DataFrame) -> bool:
        colunas_minimas = {
            "ORIGEM",
            "DESTINO",
            "VALOR_TABELA",
        }

        return colunas_minimas.issubset(set(df.columns))

    def _limpar_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        df["ORIGEM"] = df["ORIGEM"].apply(limpar_regiao)
        df["DESTINO"] = df["DESTINO"].apply(limpar_regiao)
        df["VALOR_TABELA"] = df["VALOR_TABELA"].apply(
            normalizar_valor_monetario
        )

        df = df.dropna(subset=["ORIGEM", "DESTINO"])
        df = df[df["ORIGEM"] != ""]
        df = df[df["DESTINO"] != ""]

        df = df[~df["ORIGEM"].str.contains("TOTAL", na=False)]
        df = df[~df["DESTINO"].str.contains("TOTAL", na=False)]

        df = df[df["VALOR_TABELA"] > 0]

        return df

    def _exibir_debug_primeiras_linhas(self, df_bruto: pd.DataFrame) -> None:
        print("🔎 DEBUG: Primeiras linhas lidas do Excel:")

        limite = min(len(df_bruto), 12)

        for indice in range(limite):
            linha = df_bruto.iloc[indice].tolist()
            linha_normalizada = [normalizar_texto(valor) for valor in linha]
            print(f"Linha {indice}: {linha_normalizada}")

    def _carregar_dados_simulados_da_imagem(self) -> None:
        self._regras_aprendidas["FRUTAL"] = RegraRegiao(
            regiao="FRUTAL",
            taxa_entrega=12.00,
            multiplicador_urgencia=1.0,
            restricoes=["Alíquota ICMS: 12%", "Entrega em Área Rural"],
        )

        self._regras_aprendidas["CONTAGEM"] = RegraRegiao(
            regiao="CONTAGEM",
            taxa_coleta=15.00,
            restricoes=["Distrito Industrial"],
        )
def listar_regras_aprendidas(self) -> list[dict]:
    """
    Retorna as regras aprendidas em formato exibível no Streamlit.
    """

    regras = []

    for nome_regiao, regra in self._regras_aprendidas.items():
        regras.append(
            {
                "Região": nome_regiao,
                "Taxa Coleta": regra.taxa_coleta,
                "Taxa Entrega": regra.taxa_entrega,
                "Multiplicador Urgência": regra.multiplicador_urgencia,
                "Restrições": ", ".join(regra.restricoes)
                if regra.restricoes
                else "Nenhuma",
            }
        )

    return regras

    def buscar_por_regiao(self, nome_regiao: str) -> RegraRegiao:
        nome_limpo = limpar_regiao(nome_regiao)

        return self._regras_aprendidas.get(
            nome_limpo,
            RegraRegiao(regiao=nome_limpo),
        )