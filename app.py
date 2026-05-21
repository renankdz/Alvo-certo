import os
import traceback

import pandas as pd
import streamlit as st

from adapters.rob_minerador import RobOMineradorExcel
from application.engine_cotacao import CotacaoEngine
from application.servico_prospeccao import ServicoProspeccao
from domain.entities import Carga, SolicitacaoCotacao


# ============================================================
# CONFIGURAÇÃO DA PÁGINA
# ============================================================

st.set_page_config(
    page_title="Alvo Certo v2.0 | Dashboard Logística",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CSS CUSTOMIZADO
# ============================================================

st.markdown(
    """
    <style>
    .main {
        background-color: #0f172a;
        color: #f8fafc;
    }

    .stButton>button {
        width: 100%;
        border-radius: 10px;
        background-color: #10b981;
        color: white;
        border: none;
        height: 3em;
        font-weight: bold;
    }

    .stTextInput>div>div>input {
        border-radius: 10px;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }

    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        font-weight: bold;
    }

    div[data-testid="stExpander"] {
        border: 1px solid #334155;
        border-radius: 15px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def obter_caminho_planilha(arquivo_upload):
    """
    Define qual planilha será usada:
    - se o usuário enviar uma planilha, salva temporariamente;
    - caso contrário, usa cotacoes_historico.xlsx da raiz do projeto.
    """

    if arquivo_upload:
        caminho_temporario = "temp_planilha.xlsx"

        with open(caminho_temporario, "wb") as arquivo:
            arquivo.write(arquivo_upload.getbuffer())

        return caminho_temporario

    return os.path.join(os.path.dirname(__file__), "cotacoes_historico.xlsx")


def pegar_campo(objeto, *nomes, padrao=None):
    """
    Lê campo tanto de dict quanto de objeto.
    """

    for nome in nomes:
        if isinstance(objeto, dict) and nome in objeto:
            return objeto[nome]

        if hasattr(objeto, nome):
            return getattr(objeto, nome)

    return padrao


def normalizar_float(valor):
    """
    Converte valor para float de forma segura.
    """

    if valor is None:
        return None

    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def normalizar_lead(lead):
    """
    Converte qualquer formato de lead para um dict padronizado.
    """

    nome = pegar_campo(
        lead,
        "nome_empresa",
        "nome",
        "name",
        "empresa",
        padrao="Empresa sem nome",
    )

    segmento = pegar_campo(
        lead,
        "segmento",
        "categoria",
        "tipo",
        padrao="Indústria",
    )

    latitude = pegar_campo(
        lead,
        "latitude",
        "lat",
        padrao=None,
    )

    longitude = pegar_campo(
        lead,
        "longitude",
        "lon",
        "lng",
        padrao=None,
    )

    detalhes = pegar_campo(
        lead,
        "detalhes",
        "display_name",
        "endereco",
        "address",
        padrao="Sem detalhes disponíveis.",
    )

    probabilidade = pegar_campo(
        lead,
        "probabilidade_fechar",
        "probabilidade",
        "score",
        padrao=0,
    )

    return {
        "nome": str(nome) if nome else "Empresa sem nome",
        "segmento": str(segmento) if segmento else "Indústria",
        "lat": normalizar_float(latitude),
        "lon": normalizar_float(longitude),
        "detalhes": str(detalhes) if detalhes else "Sem detalhes disponíveis.",
        "probabilidade": probabilidade,
    }


def normalizar_leads(leads):
    """
    Normaliza uma lista de leads vindos do serviço de prospecção.
    """

    if not leads:
        return []

    return [normalizar_lead(lead) for lead in leads]


def montar_dataframe_mapa(leads_normalizados):
    """
    Cria DataFrame compatível com st.map.
    """

    dados_mapa = []

    for lead in leads_normalizados:
        if lead["lat"] is None or lead["lon"] is None:
            continue

        dados_mapa.append(
            {
                "lat": lead["lat"],
                "lon": lead["lon"],
                "name": lead["nome"],
            }
        )

    return pd.DataFrame(dados_mapa)


def formatar_probabilidade(valor):
    """
    Formata probabilidade de fechamento para exibição.
    """

    if isinstance(valor, (int, float)):
        if 0 <= valor <= 1:
            return f"{valor:.0%}"

        return f"{valor:.0f}%"

    return str(valor)


def exibir_diagnostico_leads(leads_reais):
    """
    Mostra o formato bruto dos leads para diagnóstico.
    """

    with st.expander("🔎 Diagnóstico técnico dos leads"):
        st.write("Quantidade recebida:", len(leads_reais))

        for indice, lead in enumerate(leads_reais[:5], start=1):
            st.write(f"Lead #{indice}")
            st.write("Tipo:", type(lead).__name__)

            if isinstance(lead, dict):
                st.json(lead)
            else:
                try:
                    st.write(vars(lead))
                except TypeError:
                    st.write(str(lead))


def obter_regras_aprendidas(robo_minerador):
    """
    Obtém as regras aprendidas pelo Robô Minerador.

    Funciona mesmo se o método listar_regras_aprendidas ainda não existir
    dentro de adapters/rob_minerador.py.
    """

    if hasattr(robo_minerador, "listar_regras_aprendidas"):
        return robo_minerador.listar_regras_aprendidas()

    regras_memoria = getattr(robo_minerador, "_regras_aprendidas", {})

    regras = []

    for nome_regiao, regra in regras_memoria.items():
        regras.append(
            {
                "Região": nome_regiao,
                "Taxa Coleta": getattr(regra, "taxa_coleta", 0.0),
                "Taxa Entrega": getattr(regra, "taxa_entrega", 0.0),
                "Multiplicador Urgência": getattr(
                    regra,
                    "multiplicador_urgencia",
                    1.0,
                ),
                "Restrições": ", ".join(getattr(regra, "restricoes", []))
                if getattr(regra, "restricoes", [])
                else "Nenhuma",
            }
        )

    return regras


def carregar_dados_brutos_fretes(caminho_base):
    """
    Tenta carregar a aba de fretes para exibição na aba Analytics.
    """

    try:
        return pd.read_excel(caminho_base, sheet_name="🚚 Fretes", header=None)
    except Exception:
        return pd.read_excel(caminho_base, header=None)


# ============================================================
# APLICAÇÃO PRINCIPAL
# ============================================================

def main():
    st.title("🎯 ALVO CERTO v2.0")
    st.subheader("Inteligência de Cotação e Prospecção Industrial")

    # ========================================================
    # SIDEBAR
    # ========================================================

    with st.sidebar:
        st.header("⚙️ Configurações")

        arquivo_upload = st.file_uploader(
            "Carregar Planilha de Histórico",
            type=["xlsx"],
        )

        caminho_base = obter_caminho_planilha(arquivo_upload)

        if arquivo_upload:
            st.success("Planilha carregada com sucesso!")

        st.divider()

        cidade_prospeccao = st.text_input(
            "Cidade para Prospecção",
            value="CONTAGEM",
        )

        botao_prospectar = st.button("🚀 Iniciar Mineração")

    # ========================================================
    # INICIALIZAÇÃO DOS SERVIÇOS
    # ========================================================

    robo_minerador = RobOMineradorExcel(caminho_excel=caminho_base)
    motor = CotacaoEngine(repositorio_regras=robo_minerador)
    prospector = ServicoProspeccao()

    # ========================================================
    # ABAS
    # ========================================================

    tab_cotacao, tab_leads, tab_analytics = st.tabs(
        [
            "💰 Motor de Cotação",
            "📡 Leads Minerados",
            "📊 Analytics",
        ]
    )

    # ========================================================
    # ABA: COTAÇÃO
    # ========================================================

    with tab_cotacao:
        st.markdown("### Simular Novo Frete")

        col1, col2 = st.columns(2)

        with col1:
            origem = st.selectbox(
                "Origem",
                ["CONTAGEM", "BELO HORIZONTE", "BETIM"],
            )

            destino = st.text_input(
                "Destino",
                value="FRUTAL",
            )

            id_orc = st.text_input(
                "ID Orçamento",
                value="ORC-3648",
            )

        with col2:
            peso = st.number_input(
                "Peso (kg)",
                min_value=0.01,
                value=2.0,
            )

            valor_merc = st.number_input(
                "Valor Mercadoria (R$)",
                min_value=0.0,
                value=6296.55,
            )

            tipo_prod = st.selectbox(
                "Tipo de Produto",
                ["DIVERSOS", "QUIMICOS", "MAQUINAS"],
            )

        if st.button("Calcular Frete"):
            try:
                carga = Carga(
                    peso_kg=peso,
                    volume_m3=0.1,
                    valor_mercadoria=valor_merc,
                    tipo_produto=tipo_prod,
                )

                pedido = SolicitacaoCotacao(
                    id_solicitacao=id_orc.strip(),
                    cliente_id="CLIENTE_WEB",
                    origem_regiao=origem.strip().upper(),
                    destino_regiao=destino.strip().upper(),
                    carga=carga,
                )

                resultado = motor.calcular_frete(pedido)

                valor_total = resultado.get("valor_total_frete", 0)
                peso_considerado = resultado.get("peso_considerado_kg", 0)
                restricoes = resultado.get("restricoes_aplicadas", [])

                st.success(f"### Valor Estimado: R$ {valor_total}")

                with st.expander("Ver detalhes do cálculo"):
                    st.write(f"**Peso Considerado:** {peso_considerado} kg")

                    if restricoes:
                        st.write(f"**Alertas:** {', '.join(restricoes)}")
                    else:
                        st.write("**Alertas:** Nenhuma restrição aplicada.")

            except Exception as erro:
                st.error(f"Erro ao calcular frete: {erro}")

                with st.expander("Diagnóstico técnico do erro"):
                    st.code(traceback.format_exc())

    # ========================================================
    # ABA: LEADS
    # ========================================================

    with tab_leads:
        st.markdown(f"### 📍 Prospecção Geográfica em {cidade_prospeccao}")

        if botao_prospectar:
            with st.spinner(
                "🤖 Robô Minerador conectando ao OpenStreetMap em tempo real..."
            ):
                try:
                    leads_reais = prospector.executar_prospeccao(
                        cidade_prospeccao.strip()
                    )

                    if not leads_reais:
                        st.warning(
                            "⚠️ Nenhuma indústria mapeada foi devolvida pelo servidor "
                            "para esta combinação. Tente outra cidade próxima."
                        )
                    else:
                        leads_normalizados = normalizar_leads(leads_reais)

                        st.success(
                            f"🔥 Encontrei {len(leads_normalizados)} "
                            f"oportunidades mapeadas nesta região!"
                        )

                        dados_mapa = montar_dataframe_mapa(leads_normalizados)

                        if not dados_mapa.empty:
                            st.map(
                                dados_mapa,
                                size=20,
                                color="#10b981",
                            )
                        else:
                            st.warning(
                                "Os leads foram encontrados, mas nenhum veio com "
                                "latitude/longitude válida para exibir no mapa."
                            )
                            exibir_diagnostico_leads(leads_reais)

                        st.markdown("### 🏢 Lista de Oportunidades Identificadas")
                        st.divider()

                        for lead in leads_normalizados:
                            with st.container():
                                coluna_info, coluna_score = st.columns([3, 1])

                                with coluna_info:
                                    st.markdown(f"**🏢 {lead['nome']}**")
                                    st.caption(f"🏭 Segmento: {lead['segmento']}")
                                    st.caption(f"📝 {lead['detalhes']}")

                                with coluna_score:
                                    st.info(
                                        f"⚡ {formatar_probabilidade(lead['probabilidade'])}"
                                    )

                                st.divider()

                except Exception as erro:
                    st.error(f"Erro ao executar prospecção: {erro}")

                    with st.expander("Diagnóstico técnico do erro"):
                        st.write("Tipo do erro:", type(erro).__name__)
                        st.write("Mensagem:", str(erro))
                        st.code(traceback.format_exc())

        else:
            st.info(
                "💡 Digite a cidade na barra lateral e clique em "
                "'Iniciar Mineração' para ver os leads no mapa."
            )

    # ========================================================
    # ABA: ANALYTICS
    # ========================================================

    with tab_analytics:
        st.markdown("### 🤖 Aprendizado do Robô Minerador")
        st.write("Regras extraídas da planilha de histórico de fretes.")

        try:
            regras_aprendidas = obter_regras_aprendidas(robo_minerador)

            if regras_aprendidas:
                st.success(
                    f"Robô Minerador carregado com sucesso. "
                    f"{len(regras_aprendidas)} região(ões) aprendida(s)."
                )

                df_regras = pd.DataFrame(regras_aprendidas)

                st.dataframe(
                    df_regras,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.warning("Nenhuma regra foi aprendida a partir da planilha.")

        except Exception as erro:
            st.error(f"Erro ao exibir regras aprendidas: {erro}")

            with st.expander("Diagnóstico técnico do erro"):
                st.code(traceback.format_exc())

        st.divider()

        st.markdown("### 📊 Dados brutos da planilha")

        try:
            df_view = carregar_dados_brutos_fretes(caminho_base)

            st.dataframe(
                df_view,
                use_container_width=True,
            )

        except Exception as erro:
            st.warning(f"Não consegui exibir os dados brutos da planilha: {erro}")

            with st.expander("Diagnóstico técnico do erro"):
                st.code(traceback.format_exc())


# ============================================================
# ENTRYPOINT
# ============================================================

if __name__ == "__main__":
    main()