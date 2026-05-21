import streamlit as st
import os
import pandas as pd
from domain.entities import Carga, SolicitacaoCotacao
from adapters.rob_minerador import RobOMineradorExcel
from application.engine_cotacao import CotacaoEngine
from application.servico_prospeccao import ServicoProspeccao

# Configuração de Página de Elite
st.set_page_config(
    page_title="Alvo Certo v2.0 | Dashboard Logística",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilização CSS Customizada para o visual "SaaS de Elite"
st.markdown("""
    <style>
    .main { background-color: #0f172a; color: #f8fafc; }
    .stButton>button { width: 100%; border-radius: 10px; background-color: #10b981; color: white; border: none; height: 3em; font-weight: bold; }
    .stTextInput>div>div>input { border-radius: 10px; }
    .stTabs [data-baseweb="tab-list"] { gap: 24px; }
    .stTabs [data-baseweb="tab"] { height: 50px; white-space: pre-wrap; font-weight: bold; }
    div[data-testid="stExpander"] { border: 1px solid #334155; border-radius: 15px; }
    </style>
    """, unsafe_allow_html=True)

def main():
    st.title("🎯 ALVO CERTO v2.0")
    st.subheader("Inteligência de Cotação e Prospecção Industrial")

    # Sidebar: Configurações e Upload
    with st.sidebar:
        st.header("⚙️ Configurações")
        arquivo_upload = st.file_uploader("Carregar Planilha de Histórico", type=["xlsx"])
        
        if arquivo_upload:
            # Salva temporariamente para o robô ler
            with open("temp_planilha.xlsx", "wb") as f:
                f.write(arquivo_upload.getbuffer())
            st.success("Planilha carregada com sucesso!")
            caminho_base = "temp_planilha.xlsx"
        else:
            caminho_base = os.path.join(os.path.dirname(__file__), "cotacoes_historico.xlsx")

        st.divider()
        cidade_prospeccao = st.text_input("Cidade para Prospecção", value="CONTAGEM")
        botao_prospectar = st.button("🚀 Iniciar Mineração")

    # Inicialização dos Motores
    robo_minerador = RobOMineradorExcel(caminho_excel=caminho_base)
    motor = CotacaoEngine(repositorio_regras=robo_minerador)
    prospector = ServicoProspeccao()

    # Layout em Abas
    tab_cotacao, tab_leads, tab_analytics = st.tabs(["💰 Motor de Cotação", "📡 Leads Minerados", "📊 Analytics"])

    with tab_cotacao:
        st.markdown("### Simular Novo Frete")
        col1, col2 = st.columns(2)
        
        with col1:
            origem = st.selectbox("Origem", ["CONTAGEM", "BELO HORIZONTE", "BETIM"])
            destino = st.text_input("Destino", value="FRUTAL")
            id_orc = st.text_input("ID Orçamento", value="ORC-3648")
        
        with col2:
            peso = st.number_input("Peso (kg)", value=2.0)
            valor_merc = st.number_input("Valor Mercadoria (R$)", value=6296.55)
            tipo_prod = st.selectbox("Tipo de Produto", ["DIVERSOS", "QUIMICOS", "MAQUINAS"])

        if st.button("Calcular Frete"):
            carga = Carga(peso_kg=peso, volume_m3=0.1, valor_mercadoria=valor_merc, tipo_produto=tipo_prod)
            pedido = SolicitacaoCotacao(
                id_solicitacao=id_orc,
                cliente_id="CLIENTE_WEB",
                origem_regiao=origem,
                destino_regiao=destino.upper(),
                carga=carga
            )
            
            res = motor.calcular_frete(pedido)
            
            st.success(f"### Valor Estimado: R$ {res['valor_total_frete']}")
            with st.expander("Ver detalhes do cálculo"):
                st.write(f"**Peso Cubado:** {res['peso_considerado_kg']} kg")
                st.write(f"**Alertas:** {', '.join(res['restricoes_aplicadas'])}")

    with tab_leads:
        st.markdown(f"### 📍 Prospecção Geográfica em {cidade_prospeccao}")
        
        if botao_prospectar:
            with st.spinner("🤖 Robô Minerador conectando ao OpenStreetMap em tempo real..."):
                # Executa a busca real pelo adaptador configurado
                leads_reais = prospector.executar_prospeccao(cidade_prospeccao)
                
                if leads_reais:
                    st.success(f"🔥 Encontrei {len(leads_reais)} indústrias ativas mapeadas nesta região!")
                                        
                    # 1. CONSTRUÇÃO DO MAPA INTERATIVO
                    # Criamos um DataFrame estruturado para alimentar o mapa do Streamlit
                    lista_de_dados = []
                    for lead in leads_reais:
                        lista_de_dados.append({    
                            "latitude": float(lead.latitude),
                            "longitude": float(lead.longitude),
                            "name": lead.nome_empresa
                        } for lead in leads_reais
                    })
                    
                    dados_mapa = pd.dataframe(lista_de_dados)
                    st.map(dados_mapa, size=20, color="#10b981")
                    
                    st.markdown("### 🏢 Lista de Oportunidades Identificadas")
                    st.divider()
                    
                    # 2. EXIBIÇÃO EM CARDS ELEGANTES
                    for lead in leads_reais:
                        with st.container():
                            c1, c2 = st.columns([3, 1])
                            with c1:
                                st.markdown(f"**🏢 {lead.nome_empresa}**")
                                st.caption(f"📝 {lead['detalhes']}")
                            with c2:
                                st.info(f"⚡ {lead.probabilidade_fechar}")
                            st.divider()
                else:
                    st.warning("⚠️ Nenhuma indústria mapeada foi devolvida pelo servidor para esta combinação. Tente outra cidade próxima.")
        else:
            st.info("💡 Digite a cidade na barra lateral e clique em 'Iniciar Mineração' para ver a mágica acontecer no mapa.")

    with tab_analytics:
        st.markdown("### Aprendizado do Robô")
        st.write("Dados extraídos da última planilha minerada.")
        # Exemplo de visualização simples do conhecimento do robô
        if arquivo_upload:
            df_view = pd.read_excel(arquivo_upload)
            st.line_chart(df_view['VALOR TABELA'])
        else:
            st.info("Carregue uma planilha para ver a análise histórica.")

if __name__ == "__main__":
    main()
