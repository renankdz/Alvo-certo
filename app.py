import traceback

import pandas as pd
import streamlit as st

from application.servico_busca_leads import ServicoBuscaLeads


st.set_page_config(
    page_title="Alvo Certo | ProspecÃ§Ã£o LogTech",
    page_icon="ðŸŽ¯",
    layout="wide",
)


SEGMENTOS_PADRAO = [
    "IndÃºstrias",
    "FÃ¡bricas",
    "Transportadoras",
    "Distribuidoras",
    "Operadores logÃ­sticos",
    "Centros de distribuiÃ§Ã£o",
    "MetalÃºrgicas",
    "IndÃºstrias de alimentos",
    "Bebidas",
    "Embalagens",
    "Atacadistas",
]


STATUS_LEAD = [
    "Novo",
    "Validado",
    "Contato encontrado",
    "E-mail enviado",
    "Em negociaÃ§Ã£o",
    "CotaÃ§Ã£o enviada",
    "Fechado",
    "Perdido",
]


def lead_para_dict(lead):
    return {
        "nome_empresa": lead.nome_empresa,
        "segmento": lead.segmento,
        "cidade": lead.cidade,
        "estado": lead.estado,
        "latitude": lead.latitude,
        "longitude": lead.longitude,
        "endereco": lead.endereco,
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
        "fonte": lead.fonte,
        "status": lead.status,
        "score_oportunidade": lead.score_oportunidade,
        "probabilidade_fechar": lead.probabilidade_fechar,
        "detalhes": lead.detalhes,
        "data_prospeccao": lead.data_prospeccao,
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

    return "CONTA ESTRATÃ‰GICA" in texto or "CONTA ESTRATEGICA" in texto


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

    df["eh_conta_estrategica"] = df.apply(eh_conta_estrategica, axis=1)

    df["empresa_mae"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Empresa mÃ£e")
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
        lambda valor: extrair_campo_detalhes(valor, "Potencial logÃ­stico")
    )
    df["dificuldade_acesso"] = df["detalhes"].apply(
        lambda valor: extrair_campo_detalhes(valor, "Dificuldade de acesso")
    )

    df["score_comercial"] = df.apply(calcular_score_comercial, axis=1)
    df["prioridade"] = df["score_comercial"].apply(classificar_prioridade)
    df["qualidade_contato"] = df.apply(classificar_qualidade_contato, axis=1)

    return df


def leads_para_dataframe(leads):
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
        "INDÃšSTRIA",
        "COMERCIO",
        "COMÃ‰RCIO",
        "TRANSPORTES",
        "TRANSPORTADORA",
        "LOGISTICA",
        "LOGÃSTICA",
        "DISTRIBUIDORA",
        "ALIMENTOS",
        "METALURGICA",
        "METALÃšRGICA",
        "EMBALAGENS",
        "CARGAS",
        "AMBEV",
        "MARS",
        "MONDELEZ",
        "NESTLÃ‰",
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
        "CONTA ESTRATÃ‰GICA",
        "CONTA ESTRATEGICA",
        "INDÃšSTRIAS",
        "INDUSTRIAS",
        "FÃBRICAS",
        "FABRICAS",
        "TRANSPORTADORAS",
        "DISTRIBUIDORAS",
        "OPERADORES LOGÃSTICOS",
        "OPERADORES LOGISTICOS",
        "CENTROS DE DISTRIBUIÃ‡ÃƒO",
        "CENTROS DE DISTRIBUICAO",
    ]

    if any(segmento_forte in segmento for segmento_forte in segmentos_fortes):
        score += 5

    termos_ruins = [
        "DISTRITO INDUSTRIAL",
        "PARQUE INDUSTRIAL",
        "PARQUE DAS INDUSTRIAS",
        "PARQUE DAS INDÃšSTRIAS",
        "CIDADE INDUSTRIAL",
        "ZONA INDUSTRIAL",
        "AREA INDUSTRIAL",
        "ÃREA INDUSTRIAL",
        "BAIRRO",
        "RUA ",
        "AVENIDA ",
        "ROTATORIA",
        "ROTATÃ“RIA",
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
        return "PrioritÃ¡rio"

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


def montar_mapa(df):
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


def main():
    st.title("Alvo Certo")
    st.subheader("AutomaÃ§Ã£o de prospecÃ§Ã£o comercial para LogTech")

    servico_leads = ServicoBuscaLeads()

    (
        tab_prospeccao,
        tab_contas,
        tab_prioritarios,
        tab_salvos,
        tab_mapa,
        tab_analytics,
    ) = st.tabs(
        [
            "Prospeco Automtica",
            "Contas Estratgicas",
            "Leads Prioritrios",
            "Leads Salvos",
            "Mapa Comercial",
            "Analytics",
        ]
    )

    with tab_prospeccao:
        st.markdown("## Buscar novos leads")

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
                "IndÃºstrias",
                "FÃ¡bricas",
                "Transportadoras",
                "Distribuidoras",
            ],
        )

        if st.button("Buscar e salvar leads"):
            if not cidade.strip() or not estado.strip():
                st.warning("Informe cidade e estado.")
            elif not segmentos:
                st.warning("Selecione pelo menos um segmento.")
            else:
                try:
                    with st.spinner("Buscando empresas na internet e salvando leads..."):
                        leads = servico_leads.buscar_e_salvar(
                            cidade=cidade.strip(),
                            estado=estado.strip(),
                            segmentos=segmentos,
                            limite_por_segmento=int(limite),
                        )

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
                    with st.expander("DiagnÃ³stico tÃ©cnico"):
                        st.code(traceback.format_exc())

    with tab_contas:
        st.markdown("## ðŸ¢ Contas estratÃ©gicas")

        leads_salvos = servico_leads.listar_salvos()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhuma conta estratÃ©gica carregada ainda.")
        else:
            df_contas = df_salvos[df_salvos["eh_conta_estrategica"]].copy()

            if df_contas.empty:
                st.info(
                    "Nenhuma conta estratÃ©gica encontrada no CSV. "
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
                    filtro_empresa = st.selectbox("Empresa mÃ£e", empresas)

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
                    df_filtrado = df_filtrado[
                        df_filtrado["frete_alvo"] == filtro_frete
                    ]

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
                m2.metric("TransferÃªncia", int(transferencia))
                m3.metric("DistribuiÃ§Ã£o urbana", int(distribuicao))
                m4.metric("Com enriquecimento", int(enriquecidas))

                m5, _, _, _ = st.columns(4)
                m5.metric("Score mÃ©dio", f"{score_medio:.1f}" if total else "0")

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
                    "â¬‡ï¸ Exportar contas estratÃ©gicas",
                    data=csv_contas,
                    file_name="contas_estrategicas_filtradas.csv",
                    mime="text/csv",
                )

    with tab_prioritarios:
        st.markdown("## ðŸ”¥ Leads prioritÃ¡rios")

        leads_salvos = servico_leads.listar_salvos()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo ainda. Rode uma prospecÃ§Ã£o primeiro.")
        else:
            col1, col2, col3 = st.columns([1, 1, 2])

            with col1:
                score_minimo = st.slider(
                    "Score mÃ­nimo",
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

            m1.metric("Leads prioritÃ¡rios", total_prioritarios)
            m2.metric("Com e-mail", int(com_email))
            m3.metric("Com telefone", int(com_telefone))
            m4.metric("Com CNPJ", int(com_cnpj))

            m5, _, _, _ = st.columns(4)
            m5.metric("Com site", int(com_site))

            st.divider()

            if df_prioritarios.empty:
                st.warning("Nenhum lead atingiu os critÃ©rios de prioridade.")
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
                    "â¬‡ï¸ Exportar leads prioritÃ¡rios",
                    data=csv_prioritarios,
                    file_name="leads_prioritarios.csv",
                    mime="text/csv",
                )

    with tab_salvos:
        st.markdown("## Leads salvos")

        leads_salvos = servico_leads.listar_salvos()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo ainda. Rode uma prospecÃ§Ã£o primeiro.")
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
                status_opcoes = ["Todos"] + sorted(df_salvos["status"].dropna().unique())
                filtro_status = st.selectbox("Filtrar por status", status_opcoes)

            df_filtrado = df_salvos.copy()

            if filtro_cidade != "Todos":
                df_filtrado = df_filtrado[df_filtrado["cidade"] == filtro_cidade]

            if filtro_segmento != "Todos":
                df_filtrado = df_filtrado[df_filtrado["segmento"] == filtro_segmento]

            if filtro_status != "Todos":
                df_filtrado = df_filtrado[df_filtrado["status"] == filtro_status]

            st.success(f"{len(df_filtrado)} leads exibidos.")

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
                st.warning("Nenhum lead com nome vÃ¡lido para atualizar status.")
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
                            st.success("Status atualizado. Recarregue a pÃ¡gina para ver.")
                        else:
                            st.error("NÃ£o consegui atualizar o status.")

            csv = df_filtrado.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "â¬‡ï¸ Exportar leads filtrados",
                data=csv,
                file_name="leads_filtrados.csv",
                mime="text/csv",
            )

    with tab_mapa:
        st.markdown("## Mapa comercial")

        leads_salvos = servico_leads.listar_salvos()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo para exibir no mapa.")
        else:
            df_mapa = montar_mapa(df_salvos)

            if df_mapa.empty:
                st.warning("Os leads salvos nÃ£o possuem coordenadas vÃ¡lidas.")
            else:
                st.map(df_mapa)

                st.dataframe(
                    preparar_dataframe_exibicao(df_salvos),
                    use_container_width=True,
                    hide_index=True,
                )

    with tab_analytics:
        st.markdown("## Analytics comercial")

        leads_salvos = servico_leads.listar_salvos()
        df = leads_para_dataframe(leads_salvos)

        if df.empty:
            st.info("Nenhum dado de leads disponÃ­vel ainda.")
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
            col2.metric("Contas estratÃ©gicas", total_contas)
            col3.metric("Score comercial mÃ©dio", f"{score_medio:.1f}")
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
