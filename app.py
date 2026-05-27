import sqlite3
import traceback
from typing import Any

import pandas as pd
import streamlit as st

from application.servico_busca_leads import ServicoBuscaLeads
from application.servico_enriquecimento_cnpj import ServicoEnriquecimentoCNPJ


st.set_page_config(
    page_title="Alvo Certo | Prospecção LogTech",
    page_icon="🎯",
    layout="wide",
)


SEGMENTOS_PADRAO = [
    "Indústrias",
    "Fábricas",
    "Transportadoras",
    "Distribuidoras",
    "Operadores logísticos",
    "Centros de distribuição",
    "Metalúrgicas",
    "Indústrias de alimentos",
    "Bebidas",
    "Embalagens",
    "Atacadistas",
]


STATUS_LEAD = [
    "Novo",
    "Validado",
    "Contato encontrado",
    "E-mail enviado",
    "Em negociação",
    "Cotação enviada",
    "Fechado",
    "Perdido",
]


@st.cache_resource
def obter_servico_leads() -> ServicoBuscaLeads:
    return ServicoBuscaLeads()


@st.cache_data(ttl=30)
def carregar_leads_salvos_cache() -> list[dict]:
    servico = obter_servico_leads()
    leads = servico.listar_salvos()

    return [lead_para_dict(lead) for lead in leads]


def invalidar_cache_leads() -> None:
    carregar_leads_salvos_cache.clear()


def lead_para_dict(lead: Any) -> dict:
    if isinstance(lead, dict):
        return {
            "nome_empresa": lead.get("nome_empresa")
            or lead.get("nome")
            or lead.get("empresa")
            or "",
            "segmento": lead.get("segmento", ""),
            "cidade": lead.get("cidade", ""),
            "estado": lead.get("estado") or lead.get("uf") or "",
            "latitude": lead.get("latitude") or lead.get("lat") or 0.0,
            "longitude": lead.get("longitude") or lead.get("lon") or 0.0,
            "endereco": lead.get("endereco", ""),
            "telefone": lead.get("telefone", ""),
            "email": lead.get("email", ""),
            "site": lead.get("site") or lead.get("website") or "",
            "cnpj": lead.get("cnpj", ""),
            "razao_social": lead.get("razao_social", ""),
            "nome_fantasia": lead.get("nome_fantasia", ""),
            "cnae": lead.get("cnae", ""),
            "porte": lead.get("porte", ""),
            "situacao_cadastral": lead.get("situacao_cadastral", ""),
            "origem_enriquecimento": lead.get("origem_enriquecimento", ""),
            "observacoes_comerciais": lead.get("observacoes_comerciais", ""),
            "fonte": lead.get("fonte") or lead.get("origem") or "",
            "status": lead.get("status", "Novo"),
            "score_oportunidade": lead.get("score_oportunidade")
            or lead.get("score_prioridade")
            or 0,
            "probabilidade_fechar": lead.get("probabilidade_fechar", 0),
            "detalhes": lead.get("detalhes") or lead.get("observacoes") or "",
            "data_prospeccao": lead.get("data_prospeccao", ""),
        }

    return {
        "nome_empresa": getattr(lead, "nome_empresa", ""),
        "segmento": getattr(lead, "segmento", ""),
        "cidade": getattr(lead, "cidade", ""),
        "estado": getattr(lead, "estado", ""),
        "latitude": getattr(lead, "latitude", 0.0),
        "longitude": getattr(lead, "longitude", 0.0),
        "endereco": getattr(lead, "endereco", ""),
        "telefone": getattr(lead, "telefone", ""),
        "email": getattr(lead, "email", ""),
        "site": getattr(lead, "site", ""),
        "cnpj": getattr(lead, "cnpj", ""),
        "razao_social": getattr(lead, "razao_social", ""),
        "nome_fantasia": getattr(lead, "nome_fantasia", ""),
        "cnae": getattr(lead, "cnae", ""),
        "porte": getattr(lead, "porte", ""),
        "situacao_cadastral": getattr(lead, "situacao_cadastral", ""),
        "origem_enriquecimento": getattr(lead, "origem_enriquecimento", ""),
        "observacoes_comerciais": getattr(lead, "observacoes_comerciais", ""),
        "fonte": getattr(lead, "fonte", getattr(lead, "origem", "")),
        "status": getattr(lead, "status", "Novo"),
        "score_oportunidade": getattr(
            lead,
            "score_oportunidade",
            getattr(lead, "score_prioridade", 0),
        ),
        "probabilidade_fechar": getattr(lead, "probabilidade_fechar", 0),
        "detalhes": getattr(lead, "detalhes", getattr(lead, "observacoes", "")),
        "data_prospeccao": getattr(lead, "data_prospeccao", ""),
    }


def texto_valido(valor) -> bool:
    if valor is None:
        return False

    texto = str(valor).strip()

    if not texto:
        return False

    return texto.lower() not in {"nan", "none", "null", "0"}


def extrair_campo_detalhes(detalhes: str, campo: str) -> str:
    if not texto_valido(detalhes):
        return ""

    partes = str(detalhes).split("|")

    for parte in partes:
        parte = parte.strip()

        if parte.upper().startswith(f"{campo.upper()}:"):
            return parte.split(":", 1)[1].strip()

    return ""


def eh_conta_estrategica(linha) -> bool:
    texto = " ".join(
        [
            str(linha.get("fonte", "")),
            str(linha.get("segmento", "")),
            str(linha.get("detalhes", "")),
        ]
    ).upper()

    return "CONTA ESTRATÉGICA" in texto or "CONTA ESTRATEGICA" in texto


def preparar_dataframe_base(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    df = df.copy()

    colunas_padrao = {
        "nome_empresa": "",
        "segmento": "",
        "cidade": "",
        "estado": "",
        "latitude": 0.0,
        "longitude": 0.0,
        "endereco": "",
        "telefone": "",
        "email": "",
        "site": "",
        "cnpj": "",
        "razao_social": "",
        "nome_fantasia": "",
        "cnae": "",
        "porte": "",
        "situacao_cadastral": "",
        "origem_enriquecimento": "",
        "observacoes_comerciais": "",
        "fonte": "",
        "status": "Novo",
        "score_oportunidade": 0.0,
        "probabilidade_fechar": 0.0,
        "detalhes": "",
        "data_prospeccao": "",
    }

    for coluna, valor_padrao in colunas_padrao.items():
        if coluna not in df.columns:
            df[coluna] = valor_padrao

    df["score_oportunidade"] = pd.to_numeric(
        df["score_oportunidade"],
        errors="coerce",
    ).fillna(0)

    df["probabilidade_fechar"] = pd.to_numeric(
        df["probabilidade_fechar"],
        errors="coerce",
    ).fillna(0)

    df["eh_conta_estrategica"] = df.apply(eh_conta_estrategica, axis=1)

    df["empresa_mae"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Empresa mãe")
    )
    df["unidade"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Unidade")
    )
    df["tipo_unidade"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Tipo")
    )
    df["regional"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Regional")
    )
    df["frete_alvo"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Frete alvo")
    )
    df["potencial_logistico"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Potencial logístico")
    )
    df["dificuldade_acesso"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Dificuldade de acesso")
    )

    df["score_comercial"] = df.apply(calcular_score_comercial, axis=1)
    df["prioridade"] = df["score_comercial"].apply(classificar_prioridade)
    df["qualidade_contato"] = df.apply(classificar_qualidade_contato, axis=1)

    return df


def leads_para_dataframe(leads) -> pd.DataFrame:
    if not leads:
        return pd.DataFrame()

    df = pd.DataFrame([lead_para_dict(lead) for lead in leads])
    return preparar_dataframe_base(df)


def calcular_score_comercial(linha) -> float:
    score = 0.0

    nome = str(linha.get("nome_empresa", "")).upper()
    segmento = str(linha.get("segmento", "")).upper()
    endereco = str(linha.get("endereco", "")).upper()
    score_oportunidade = float(linha.get("score_oportunidade", 0) or 0)
    conta_estrategica = bool(linha.get("eh_conta_estrategica", False))

    email = texto_valido(linha.get("email", ""))
    telefone = texto_valido(linha.get("telefone", ""))
    site = texto_valido(linha.get("site", ""))
    cnpj = texto_valido(linha.get("cnpj", ""))
    cnae = texto_valido(linha.get("cnae", ""))
    porte = texto_valido(linha.get("porte", ""))
    ativa = str(linha.get("situacao_cadastral", "")).upper() == "ATIVA"

    if conta_estrategica:
        score = max(score, min(score_oportunidade, 90))
        score += 15

    if email:
        score += 30

    if telefone:
        score += 25

    if site:
        score += 15

    if cnpj:
        score += 12

    if cnae:
        score += 6

    if porte:
        score += 5

    if ativa:
        score += 5

    if texto_valido(linha.get("endereco", "")):
        score += 10

    if texto_valido(linha.get("cidade", "")) and texto_valido(linha.get("estado", "")):
        score += 5

    indicadores_empresa = [
        "LTDA",
        "S/A",
        " SA",
        "INDUSTRIA",
        "INDÚSTRIA",
        "COMERCIO",
        "COMÉRCIO",
        "TRANSPORTES",
        "TRANSPORTADORA",
        "LOGISTICA",
        "LOGÍSTICA",
        "DISTRIBUIDORA",
        "ALIMENTOS",
        "METALURGICA",
        "METALÚRGICA",
        "EMBALAGENS",
        "CARGAS",
        "AMBEV",
        "MARS",
        "MONDELEZ",
        "NESTLÉ",
        "NESTLE",
        "BRF",
        "JBS",
        "PEPSICO",
        "HEINEKEN",
        "UNILEVER",
    ]

    if any(indicador in nome for indicador in indicadores_empresa):
        score += 10

    segmentos_fortes = [
        "CONTA ESTRATÉGICA",
        "CONTA ESTRATEGICA",
        "INDÚSTRIAS",
        "INDUSTRIAS",
        "FÁBRICAS",
        "FABRICAS",
        "TRANSPORTADORAS",
        "DISTRIBUIDORAS",
        "OPERADORES LOGÍSTICOS",
        "OPERADORES LOGISTICOS",
        "CENTROS DE DISTRIBUIÇÃO",
        "CENTROS DE DISTRIBUICAO",
    ]

    if any(segmento_forte in segmento for segmento_forte in segmentos_fortes):
        score += 5

    termos_ruins = [
        "DISTRITO INDUSTRIAL",
        "PARQUE INDUSTRIAL",
        "PARQUE DAS INDUSTRIAS",
        "PARQUE DAS INDÚSTRIAS",
        "CIDADE INDUSTRIAL",
        "ZONA INDUSTRIAL",
        "AREA INDUSTRIAL",
        "ÁREA INDUSTRIAL",
        "BAIRRO",
        "RUA ",
        "AVENIDA ",
        "ROTATORIA",
        "ROTATÓRIA",
        "PONTO COLETA",
        "CORREIOS",
        "GARAGEM",
    ]

    texto_completo = f"{nome} {endereco}"

    if any(termo in texto_completo for termo in termos_ruins):
        score -= 35

    if not conta_estrategica and not email and not telefone and not site:
        score = min(score, 45)

    return max(0.0, min(score, 100.0))


def classificar_prioridade(score: float) -> str:
    if score >= 80:
        return "Prioritário"

    if score >= 60:
        return "Quente"

    if score >= 40:
        return "Morno"

    return "Frio"


def classificar_qualidade_contato(linha) -> str:
    tem_email = texto_valido(linha.get("email", ""))
    tem_telefone = texto_valido(linha.get("telefone", ""))
    tem_site = texto_valido(linha.get("site", ""))

    if tem_email and tem_telefone:
        return "E-mail + telefone"

    if tem_email:
        return "E-mail"

    if tem_telefone:
        return "Telefone"

    if tem_site:
        return "Site"

    return "Sem contato"


def montar_mapa(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()

    df_mapa = df.copy()
    df_mapa["lat"] = pd.to_numeric(df_mapa["latitude"], errors="coerce")
    df_mapa["lon"] = pd.to_numeric(df_mapa["longitude"], errors="coerce")
    df_mapa["name"] = df_mapa["nome_empresa"]

    df_mapa = df_mapa.dropna(subset=["lat", "lon"])
    df_mapa = df_mapa[df_mapa["lat"] != 0]
    df_mapa = df_mapa[df_mapa["lon"] != 0]

    return df_mapa[["lat", "lon", "name"]]


def preparar_dataframe_exibicao(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    df = preparar_dataframe_base(df)

    colunas = [
        "nome_empresa",
        "segmento",
        "cidade",
        "estado",
        "telefone",
        "email",
        "site",
        "cnpj",
        "razao_social",
        "nome_fantasia",
        "cnae",
        "porte",
        "situacao_cadastral",
        "origem_enriquecimento",
        "qualidade_contato",
        "prioridade",
        "score_comercial",
        "score_oportunidade",
        "status",
        "fonte",
        "observacoes_comerciais",
        "endereco",
    ]

    colunas_existentes = [coluna for coluna in colunas if coluna in df.columns]

    return df[colunas_existentes]


def preparar_dataframe_contas_estrategicas(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    df = preparar_dataframe_base(df)

    colunas = [
        "nome_empresa",
        "empresa_mae",
        "unidade",
        "tipo_unidade",
        "regional",
        "frete_alvo",
        "potencial_logistico",
        "dificuldade_acesso",
        "cidade",
        "estado",
        "telefone",
        "email",
        "site",
        "cnpj",
        "razao_social",
        "cnae",
        "porte",
        "situacao_cadastral",
        "origem_enriquecimento",
        "prioridade",
        "score_comercial",
        "score_oportunidade",
        "status",
        "fonte",
        "observacoes_comerciais",
    ]

    colunas_existentes = [coluna for coluna in colunas if coluna in df.columns]

    return df[colunas_existentes]


def filtrar_leads_prioritarios(
    df: pd.DataFrame,
    score_minimo: int,
    exigir_contato: bool,
) -> pd.DataFrame:
    if df.empty:
        return df

    df = preparar_dataframe_base(df)

    df_prioritarios = df[df["score_comercial"] >= score_minimo].copy()

    if exigir_contato:
        tem_email = df_prioritarios["email"].astype(str).str.strip().ne("")
        tem_telefone = df_prioritarios["telefone"].astype(str).str.strip().ne("")
        tem_site = df_prioritarios["site"].astype(str).str.strip().ne("")

        df_prioritarios = df_prioritarios[tem_email | tem_telefone | tem_site]

    df_prioritarios = df_prioritarios.sort_values(
        by=["score_comercial", "score_oportunidade"],
        ascending=False,
    )

    return df_prioritarios


def render_painel_enriquecimento_cnpj() -> None:
    st.markdown("## 🧾 Enriquecimento CNPJ / Brasil.IO")

    st.caption(
        "Enriquece leads salvos com CNPJ, razão social, CNAE, porte e situação cadastral."
    )

    col1, col2 = st.columns([1, 2])

    with col1:
        limite = st.number_input(
            "Quantidade de leads para enriquecer",
            min_value=1,
            max_value=50,
            value=5,
            step=1,
        )

    with col2:
        st.info("Use poucos leads por vez para evitar excesso de chamadas externas.")

    if st.button("Enriquecer leads sem CNPJ", type="primary"):
        with st.spinner("Consultando Brasil.IO e atualizando banco..."):
            servico = ServicoEnriquecimentoCNPJ()

            resultados = servico.enriquecer_leads_sem_cnpj(
                limite_leads=int(limite),
                limite_busca_por_lead=10,
            )

        invalidar_cache_leads()

        enriquecidos = [item for item in resultados if item.get("enriquecido")]
        falhas = [item for item in resultados if not item.get("enriquecido")]

        st.success(f"Leads enriquecidos: {len(enriquecidos)}")

        if falhas:
            st.warning(f"Leads não enriquecidos: {len(falhas)}")

        if resultados:
            linhas = []

            for item in resultados:
                dados = item.get("dados") or {}

                linhas.append(
                    {
                        "lead": item.get("lead"),
                        "estado": item.get("estado"),
                        "enriquecido": item.get("enriquecido"),
                        "cnpj": dados.get("cnpj", ""),
                        "razao_social": dados.get("razao_social", ""),
                        "nome_fantasia": dados.get("nome_fantasia", ""),
                        "cnae": dados.get("cnae", ""),
                        "situacao": dados.get("situacao_cadastral", ""),
                        "erro": item.get("erro", ""),
                    }
                )

            st.dataframe(
                pd.DataFrame(linhas),
                use_container_width=True,
                hide_index=True,
            )

    st.divider()

    st.markdown("### Leads já enriquecidos")

    try:
        with sqlite3.connect("data/alvo_certo.db") as conn:
            query = """
                SELECT
                    nome_empresa,
                    cnpj,
                    razao_social,
                    nome_fantasia,
                    cnae,
                    porte,
                    situacao_cadastral,
                    origem_enriquecimento
                FROM leads
                WHERE cnpj IS NOT NULL
                  AND TRIM(cnpj) != ''
                ORDER BY nome_empresa ASC
                LIMIT 100
            """

            df = pd.read_sql_query(query, conn)

        if df.empty:
            st.info("Nenhum lead enriquecido encontrado ainda.")
        else:
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
            )

    except Exception as erro:
        st.error(f"Erro ao carregar leads enriquecidos: {erro}")


def render_painel_qualidade_leads(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Nenhum lead disponível para análise de qualidade.")
        return

    df = preparar_dataframe_base(df)

    total = len(df)
    score_medio = df["score_comercial"].mean()

    prioritarios = int((df["prioridade"] == "Prioritário").sum())
    quentes = int((df["prioridade"] == "Quente").sum())
    mornos = int((df["prioridade"] == "Morno").sum())
    frios = int((df["prioridade"] == "Frio").sum())

    com_email = int(df["email"].astype(str).str.strip().ne("").sum())
    com_telefone = int(df["telefone"].astype(str).str.strip().ne("").sum())
    com_site = int(df["site"].astype(str).str.strip().ne("").sum())
    com_cnpj = int(df["cnpj"].astype(str).str.strip().ne("").sum())

    enriquecidos = int(df["origem_enriquecimento"].astype(str).str.strip().ne("").sum())

    com_algum_contato = int(
        (
            df["email"].astype(str).str.strip().ne("")
            | df["telefone"].astype(str).str.strip().ne("")
            | df["site"].astype(str).str.strip().ne("")
        ).sum()
    )

    taxa_contato = (com_algum_contato / total) * 100 if total else 0
    taxa_cnpj = (com_cnpj / total) * 100 if total else 0
    taxa_enriquecimento = (enriquecidos / total) * 100 if total else 0

    st.markdown("### 📌 Qualidade dos leads")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total de leads", total)
    col2.metric("Score médio", f"{score_medio:.1f}")
    col3.metric("Com contato", f"{com_algum_contato} ({taxa_contato:.0f}%)")
    col4.metric("Com CNPJ", f"{com_cnpj} ({taxa_cnpj:.0f}%)")

    col5, col6, col7, col8 = st.columns(4)

    col5.metric("Prioritários", prioritarios)
    col6.metric("Quentes", quentes)
    col7.metric("Enriquecidos", f"{enriquecidos} ({taxa_enriquecimento:.0f}%)")
    col8.metric("Sem contato", total - com_algum_contato)

    with st.expander("Ver distribuição de qualidade"):
        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown("#### Prioridade")
            st.bar_chart(df["prioridade"].value_counts())

        with col_b:
            st.markdown("#### Qualidade de contato")
            st.bar_chart(df["qualidade_contato"].value_counts())

    with st.expander("Detalhamento de campos comerciais"):
        detalhe = pd.DataFrame(
            [
                {"indicador": "Com e-mail", "quantidade": com_email},
                {"indicador": "Com telefone", "quantidade": com_telefone},
                {"indicador": "Com site", "quantidade": com_site},
                {"indicador": "Com CNPJ", "quantidade": com_cnpj},
                {"indicador": "Enriquecidos", "quantidade": enriquecidos},
                {"indicador": "Prioritários", "quantidade": prioritarios},
                {"indicador": "Quentes", "quantidade": quentes},
                {"indicador": "Mornos", "quantidade": mornos},
                {"indicador": "Frios", "quantidade": frios},
            ]
        )

        st.dataframe(
            detalhe,
            use_container_width=True,
            hide_index=True,
        )


def main() -> None:
    st.title("🎯 Alvo Certo")
    st.subheader("Automação de prospecção comercial para LogTech")

    servico_leads = obter_servico_leads()

    (
        tab_prospeccao,
        tab_contas,
        tab_prioritarios,
        tab_salvos,
        tab_mapa,
        tab_analytics,
    ) = st.tabs(
        [
            "📡 Prospecção Automática",
            "🏢 Contas Estratégicas",
            "🔥 Leads Prioritários",
            "📁 Leads Salvos",
            "🗺️ Mapa Comercial",
            "📊 Analytics",
        ]
    )

    with tab_prospeccao:
        st.markdown("## 📡 Buscar novos leads")

        col1, col2, col3 = st.columns([2, 2, 1])

        with col1:
            cidade = st.text_input("Cidade", value="Betim")

        with col2:
            estado = st.text_input("Estado", value="Minas Gerais")

        with col3:
            limite = st.number_input(
                "Limite por segmento",
                min_value=1,
                max_value=30,
                value=10,
            )

        segmentos = st.multiselect(
            "Segmentos",
            SEGMENTOS_PADRAO,
            default=[
                "Indústrias",
                "Fábricas",
                "Transportadoras",
                "Distribuidoras",
            ],
        )

        if st.button("🚀 Buscar e salvar leads"):
            if not cidade.strip() or not estado.strip():
                st.warning("Informe cidade e estado.")
            elif not segmentos:
                st.warning("Selecione pelo menos um segmento.")
            else:
                try:
                    with st.spinner(
                        "Buscando empresas na internet e salvando leads..."
                    ):
                        leads = servico_leads.buscar_e_salvar(
                            cidade=cidade.strip(),
                            estado=estado.strip(),
                            segmentos=segmentos,
                            limite_por_segmento=int(limite),
                        )

                    invalidar_cache_leads()

                    df = leads_para_dataframe(leads)

                    if df.empty:
                        st.warning("Nenhum lead encontrado nessa busca.")
                    else:
                        st.success(f"{len(df)} leads encontrados e salvos.")

                        df_mapa = montar_mapa(df)

                        if not df_mapa.empty:
                            st.map(df_mapa)

                        st.dataframe(
                            preparar_dataframe_exibicao(df),
                            use_container_width=True,
                            hide_index=True,
                        )

                except Exception as erro:
                    st.error(f"Erro ao buscar leads: {erro}")
                    with st.expander("Diagnóstico técnico"):
                        st.code(traceback.format_exc())

    with tab_contas:
        st.markdown("## 🏢 Contas estratégicas")

        leads_salvos = carregar_leads_salvos_cache()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhuma conta estratégica carregada ainda.")
        else:
            df_contas = df_salvos[df_salvos["eh_conta_estrategica"]].copy()

            if df_contas.empty:
                st.info(
                    "Nenhuma conta estratégica encontrada. "
                    "Rode o script scripts/processar_unidades_estrategicas.py."
                )
            else:
                empresas = ["Todas"] + sorted(
                    [
                        empresa
                        for empresa in df_contas["empresa_mae"].dropna().unique()
                        if texto_valido(empresa)
                    ]
                )

                regionais = ["Todas"] + sorted(
                    [
                        regional
                        for regional in df_contas["regional"].dropna().unique()
                        if texto_valido(regional)
                    ]
                )

                fretes = ["Todos"] + sorted(
                    [
                        frete
                        for frete in df_contas["frete_alvo"].dropna().unique()
                        if texto_valido(frete)
                    ]
                )

                potenciais = ["Todos"] + sorted(
                    [
                        potencial
                        for potencial in df_contas["potencial_logistico"]
                        .dropna()
                        .unique()
                        if texto_valido(potencial)
                    ]
                )

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    filtro_empresa = st.selectbox("Empresa mãe", empresas)

                with col2:
                    filtro_regional = st.selectbox("Regional", regionais)

                with col3:
                    filtro_frete = st.selectbox("Frete alvo", fretes)

                with col4:
                    filtro_potencial = st.selectbox("Potencial", potenciais)

                df_filtrado = df_contas.copy()

                if filtro_empresa != "Todas":
                    df_filtrado = df_filtrado[
                        df_filtrado["empresa_mae"] == filtro_empresa
                    ]

                if filtro_regional != "Todas":
                    df_filtrado = df_filtrado[
                        df_filtrado["regional"] == filtro_regional
                    ]

                if filtro_frete != "Todos":
                    df_filtrado = df_filtrado[df_filtrado["frete_alvo"] == filtro_frete]

                if filtro_potencial != "Todos":
                    df_filtrado = df_filtrado[
                        df_filtrado["potencial_logistico"] == filtro_potencial
                    ]

                total = len(df_filtrado)
                transferencia = (
                    df_filtrado["frete_alvo"]
                    .astype(str)
                    .str.upper()
                    .str.contains("TRANSFER", na=False)
                    .sum()
                )
                distribuicao = (
                    df_filtrado["frete_alvo"]
                    .astype(str)
                    .str.upper()
                    .str.contains("DISTRIB", na=False)
                    .sum()
                )
                score_medio = df_filtrado["score_comercial"].mean()
                enriquecidas = (
                    df_filtrado["origem_enriquecimento"]
                    .astype(str)
                    .str.strip()
                    .ne("")
                    .sum()
                )

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Contas filtradas", total)
                m2.metric("Transferência", int(transferencia))
                m3.metric("Distribuição urbana", int(distribuicao))
                m4.metric("Com enriquecimento", int(enriquecidas))

                m5, _, _, _ = st.columns(4)
                m5.metric("Score médio", f"{score_medio:.1f}" if total else "0")

                st.divider()

                df_filtrado = df_filtrado.sort_values(
                    by=["score_comercial", "score_oportunidade"],
                    ascending=False,
                )

                st.dataframe(
                    preparar_dataframe_contas_estrategicas(df_filtrado),
                    use_container_width=True,
                    hide_index=True,
                )

                csv_contas = df_filtrado.to_csv(index=False).encode("utf-8-sig")

                st.download_button(
                    "⬇️ Exportar contas estratégicas",
                    data=csv_contas,
                    file_name="contas_estrategicas_filtradas.csv",
                    mime="text/csv",
                )

    with tab_prioritarios:
        st.markdown("## 🔥 Leads prioritários")

        leads_salvos = carregar_leads_salvos_cache()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo ainda. Rode uma prospecção primeiro.")
        else:
            col1, col2, col3 = st.columns([1, 1, 2])

            with col1:
                score_minimo = st.slider(
                    "Score mínimo",
                    min_value=0,
                    max_value=100,
                    value=55,
                    step=5,
                )

            with col2:
                exigir_contato = st.checkbox(
                    "Exigir contato",
                    value=True,
                )

            with col3:
                status_disponiveis = ["Todos"] + sorted(
                    df_salvos["status"].dropna().unique()
                )
                filtro_status_prioritario = st.selectbox(
                    "Status",
                    status_disponiveis,
                    key="status_prioritarios",
                )

            df_prioritarios = filtrar_leads_prioritarios(
                df_salvos,
                score_minimo=score_minimo,
                exigir_contato=exigir_contato,
            )

            if filtro_status_prioritario != "Todos":
                df_prioritarios = df_prioritarios[
                    df_prioritarios["status"] == filtro_status_prioritario
                ]

            total_prioritarios = len(df_prioritarios)
            com_email = df_prioritarios["email"].astype(str).str.strip().ne("").sum()
            com_telefone = (
                df_prioritarios["telefone"].astype(str).str.strip().ne("").sum()
            )
            com_site = df_prioritarios["site"].astype(str).str.strip().ne("").sum()
            com_cnpj = df_prioritarios["cnpj"].astype(str).str.strip().ne("").sum()

            m1, m2, m3, m4 = st.columns(4)

            m1.metric("Leads prioritários", total_prioritarios)
            m2.metric("Com e-mail", int(com_email))
            m3.metric("Com telefone", int(com_telefone))
            m4.metric("Com CNPJ", int(com_cnpj))

            m5, _, _, _ = st.columns(4)
            m5.metric("Com site", int(com_site))

            st.divider()

            if df_prioritarios.empty:
                st.warning("Nenhum lead atingiu os critérios de prioridade.")
            else:
                st.dataframe(
                    preparar_dataframe_exibicao(df_prioritarios),
                    use_container_width=True,
                    hide_index=True,
                )

                csv_prioritarios = df_prioritarios.to_csv(index=False).encode(
                    "utf-8-sig"
                )

                st.download_button(
                    "⬇️ Exportar leads prioritários",
                    data=csv_prioritarios,
                    file_name="leads_prioritarios.csv",
                    mime="text/csv",
                )

    with tab_salvos:
        st.markdown("## 📁 Leads salvos")

        leads_salvos = carregar_leads_salvos_cache()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo ainda. Rode uma prospecção primeiro.")
            render_painel_enriquecimento_cnpj()
        else:
            col1, col2, col3 = st.columns(3)

            with col1:
                cidades = ["Todos"] + sorted(df_salvos["cidade"].dropna().unique())
                filtro_cidade = st.selectbox("Filtrar por cidade", cidades)

            with col2:
                segmentos_opcoes = ["Todos"] + sorted(
                    df_salvos["segmento"].dropna().unique()
                )
                filtro_segmento = st.selectbox("Filtrar por segmento", segmentos_opcoes)

            with col3:
                status_opcoes = ["Todos"] + sorted(
                    df_salvos["status"].dropna().unique()
                )
                filtro_status = st.selectbox("Filtrar por status", status_opcoes)

            col4, col5, col6 = st.columns(3)

            with col4:
                prioridades = ["Todas"] + sorted(
                    df_salvos["prioridade"].dropna().unique()
                )
                filtro_prioridade = st.selectbox("Filtrar por prioridade", prioridades)

            with col5:
                qualidade = ["Todas"] + sorted(
                    df_salvos["qualidade_contato"].dropna().unique()
                )
                filtro_qualidade = st.selectbox(
                    "Filtrar por qualidade de contato", qualidade
                )

            with col6:
                filtro_cnpj = st.selectbox(
                    "Filtrar por CNPJ", ["Todos", "Com CNPJ", "Sem CNPJ"]
                )

                df_filtrado = df_salvos.copy()

            if filtro_cidade != "Todos":
                df_filtrado = df_filtrado[df_filtrado["cidade"] == filtro_cidade]

            if filtro_segmento != "Todos":
                df_filtrado = df_filtrado[df_filtrado["segmento"] == filtro_segmento]

            if filtro_status != "Todos":
                df_filtrado = df_filtrado[df_filtrado["status"] == filtro_status]

            if filtro_prioridade != "Todas":
                df_filtrado = df_filtrado[
                    df_filtrado["prioridade"] == filtro_prioridade
                ]

            if filtro_qualidade != "Todas":
                df_filtrado = df_filtrado[
                    df_filtrado["qualidade_contato"] == filtro_qualidade
                ]

            if filtro_cnpj == "Com CNPJ":
                df_filtrado = df_filtrado[
                    df_filtrado["cnpj"].astype(str).str.strip().ne("")
                ]

            elif filtro_cnpj == "Sem CNPJ":
                df_filtrado = df_filtrado[
                    df_filtrado["cnpj"].astype(str).str.strip().eq("")
                ]

            st.success(f"{len(df_filtrado)} leads exibidos.")

            render_painel_qualidade_leads(df_filtrado)

            st.divider()

            st.dataframe(
                preparar_dataframe_exibicao(df_filtrado),
                use_container_width=True,
                hide_index=True,
            )

            st.divider()
            st.markdown("### Atualizar status do lead")

            nomes_leads = sorted(
                [
                    str(nome)
                    for nome in df_salvos["nome_empresa"].dropna().unique()
                    if str(nome).strip()
                ]
            )

            if not nomes_leads:
                st.warning("Nenhum lead com nome válido para atualizar status.")
            else:
                col_a, col_b, col_c = st.columns([3, 2, 1])

                with col_a:
                    nome_escolhido = str(st.selectbox("Lead", nomes_leads))

                with col_b:
                    novo_status = str(st.selectbox("Novo status", STATUS_LEAD))

                with col_c:
                    st.write("")
                    st.write("")

                    if st.button("Salvar status"):
                        atualizado = servico_leads.atualizar_status_lead(
                            nome_empresa=nome_escolhido,
                            novo_status=novo_status,
                        )

                        if atualizado:
                            invalidar_cache_leads()
                            st.success("Status atualizado.")
                            st.rerun()
                        else:
                            st.error("Não consegui atualizar o status.")

            csv = df_filtrado.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "⬇️ Exportar leads filtrados",
                data=csv,
                file_name="leads_filtrados.csv",
                mime="text/csv",
            )

            st.divider()

            render_painel_enriquecimento_cnpj()

    with tab_mapa:
        st.markdown("## 🗺️ Mapa comercial")

        leads_salvos = carregar_leads_salvos_cache()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo para exibir no mapa.")
        else:
            df_mapa = montar_mapa(df_salvos)

            if df_mapa.empty:
                st.warning("Os leads salvos não possuem coordenadas válidas.")
            else:
                st.map(df_mapa)

                st.dataframe(
                    preparar_dataframe_exibicao(df_salvos),
                    use_container_width=True,
                    hide_index=True,
                )

    with tab_analytics:
        st.markdown("## 📊 Analytics comercial")

        leads_salvos = carregar_leads_salvos_cache()
        df = leads_para_dataframe(leads_salvos)

        if df.empty:
            st.info("Nenhum dado de leads disponível ainda.")
        else:
            total_leads = len(df)
            total_contas = int(df["eh_conta_estrategica"].sum())
            score_medio = df["score_comercial"].mean()
            cidades_unicas = df["cidade"].nunique()
            segmentos_unicos = df["segmento"].nunique()
            leads_com_email = df["email"].astype(str).str.strip().ne("").sum()
            leads_com_site = df["site"].astype(str).str.strip().ne("").sum()
            leads_com_telefone = df["telefone"].astype(str).str.strip().ne("").sum()
            leads_com_cnpj = df["cnpj"].astype(str).str.strip().ne("").sum()

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total de leads", total_leads)
            col2.metric("Contas estratégicas", total_contas)
            col3.metric("Score comercial médio", f"{score_medio:.1f}")
            col4.metric("Com e-mail", int(leads_com_email))

            col5, col6, col7, col8 = st.columns(4)

            col5.metric("Com telefone", int(leads_com_telefone))
            col6.metric("Com site", int(leads_com_site))
            col7.metric("Com CNPJ", int(leads_com_cnpj))
            col8.metric("Cidades", cidades_unicas)

            st.metric("Segmentos", segmentos_unicos)

            st.divider()

            st.markdown("### Leads por prioridade")
            st.bar_chart(df["prioridade"].value_counts())

            st.markdown("### Leads por qualidade de contato")
            st.bar_chart(df["qualidade_contato"].value_counts())

            st.markdown("### Leads por segmento")
            st.bar_chart(df["segmento"].value_counts())

            st.markdown("### Leads por cidade")
            st.bar_chart(df["cidade"].value_counts())

            st.markdown("### Leads por status")
            st.bar_chart(df["status"].value_counts())

            st.markdown("### Dados completos")
            st.dataframe(
                preparar_dataframe_exibicao(df),
                use_container_width=True,
                hide_index=True,
            )


if __name__ == "__main__":
    main()
