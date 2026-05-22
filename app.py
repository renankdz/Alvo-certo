import traceback

import pandas as pd
import streamlit as st

from application.servico_busca_leads import ServicoBuscaLeads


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
        "fonte": lead.fonte,
        "status": lead.status,
        "score_oportunidade": lead.score_oportunidade,
        "probabilidade_fechar": lead.probabilidade_fechar,
        "detalhes": lead.detalhes,
        "data_prospeccao": lead.data_prospeccao,
    }


def leads_para_dataframe(leads):
    if not leads:
        return pd.DataFrame()

    return pd.DataFrame([lead_para_dict(lead) for lead in leads])


def montar_mapa(df):
    if df.empty:
        return pd.DataFrame()

    df_mapa = df.copy()
    df_mapa["lat"] = pd.to_numeric(df_mapa["latitude"], errors="coerce")
    df_mapa["lon"] = pd.to_numeric(df_mapa["longitude"], errors="coerce")
    df_mapa["name"] = df_mapa["nome_empresa"]

    df_mapa = df_mapa.dropna(subset=["lat", "lon"])

    return df_mapa[["lat", "lon", "name"]]


def classificar_qualidade(score: float) -> str:
    if score >= 75:
        return "Alta"

    if score >= 55:
        return "Média"

    return "Baixa"


def preparar_dataframe_exibicao(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    df = df.copy()

    df["qualidade"] = df["score_oportunidade"].apply(classificar_qualidade)

    colunas = [
        "nome_empresa",
        "segmento",
        "cidade",
        "estado",
        "telefone",
        "email",
        "site",
        "qualidade",
        "score_oportunidade",
        "status",
        "fonte",
        "endereco",
    ]

    colunas_existentes = [coluna for coluna in colunas if coluna in df.columns]

    return df[colunas_existentes]


def main():
    st.title("🎯 Alvo Certo")
    st.subheader("Automação de prospecção comercial para LogTech")

    servico_leads = ServicoBuscaLeads()

    tab_prospeccao, tab_salvos, tab_mapa, tab_cotacao, tab_analytics = st.tabs(
        [
            "📡 Prospecção Automática",
            "📁 Leads Salvos",
            "🗺️ Mapa Comercial",
            "💰 Cotação",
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
                        st.success(f"{len(df)} lead(s) encontrados e salvos.")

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

    with tab_salvos:
        st.markdown("## 📁 Leads salvos")

        leads_salvos = servico_leads.listar_salvos()
        df_salvos = leads_para_dataframe(leads_salvos)

        if df_salvos.empty:
            st.info("Nenhum lead salvo ainda. Rode uma prospecção primeiro.")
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

            st.success(f"{len(df_filtrado)} lead(s) exibido(s).")

            st.dataframe(
                preparar_dataframe_exibicao(df_filtrado),
                use_container_width=True,
                hide_index=True,
            )

            st.divider()
            st.markdown("### Atualizar status do lead")

            nomes_leads = sorted(df_salvos["nome_empresa"].dropna().unique())

            col_a, col_b, col_c = st.columns([3, 2, 1])

            with col_a:
                nome_escolhido = st.selectbox("Lead", nomes_leads)

            with col_b:
                novo_status = st.selectbox("Novo status", STATUS_LEAD)

            with col_c:
                st.write("")
                st.write("")

                if st.button("Salvar status"):
                    atualizado = servico_leads.atualizar_status_lead(
                        nome_empresa=nome_escolhido,
                        novo_status=novo_status,
                    )

                    if atualizado:
                        st.success("Status atualizado. Recarregue a página para ver.")
                    else:
                        st.error("Não consegui atualizar o status.")

            csv = df_filtrado.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "⬇️ Exportar leads filtrados",
                data=csv,
                file_name="leads_filtrados.csv",
                mime="text/csv",
            )

    with tab_mapa:
        st.markdown("## 🗺️ Mapa comercial")

        leads_salvos = servico_leads.listar_salvos()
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

    with tab_cotacao:
        st.markdown("## 💰 Cotação")

        st.warning(
            "O módulo de cotação foi colocado como secundário nesta versão. "
            "O foco atual do MVP é prospecção automática de leads."
        )

        st.info(
            "Próxima etapa técnica: refatorar a cotação para não depender mais "
            "diretamente do RobOMineradorExcel nem de planilha obrigatória."
        )

    with tab_analytics:
        st.markdown("## 📊 Analytics comercial")

        leads_salvos = servico_leads.listar_salvos()
        df = leads_para_dataframe(leads_salvos)

        if df.empty:
            st.info("Nenhum dado de leads disponível ainda.")
        else:
            total_leads = len(df)
            score_medio = df["score_oportunidade"].mean()
            cidades_unicas = df["cidade"].nunique()
            segmentos_unicos = df["segmento"].nunique()
            leads_com_email = df["email"].astype(str).str.strip().ne("").sum()
            leads_com_site = df["site"].astype(str).str.strip().ne("").sum()
            leads_com_telefone = df["telefone"].astype(str).str.strip().ne("").sum()

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total de leads", total_leads)
            col2.metric("Score médio", f"{score_medio:.1f}")
            col3.metric("Com e-mail", leads_com_email)
            col4.metric("Com telefone", leads_com_telefone)

            col5, col6, col7 = st.columns(3)

            col5.metric("Com site", leads_com_site)
            col6.metric("Cidades", cidades_unicas)
            col7.metric("Segmentos", segmentos_unicos)

            st.divider()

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