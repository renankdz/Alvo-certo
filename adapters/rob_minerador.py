# adapters/rob_minerador.py
import pandas as pd
from domain.entities import RegraRegiao
from application.interfaces import RegraRegiaoRepository

class RobOMineradorExcel(RegraRegiaoRepository):
    """O Robô Minerador que lê o histórico de planilhas Excel para aprender as manhas."""
    
    def __init__(self, caminho_excel: str = None):
        self.caminho_excel = caminho_excel
        # Dicionário na memória para guardar o que o robô aprendeu
        self._regras_aprendidas = {}
        
        if caminho_excel:
            self.minerar_planilha()
        else:
            self._carregar_dados_simulados_da_imagem()

    def minerar_planilha(self):
        try:
            df = pd.read_excel(self.caminho_excel)
            
            # Ajuste: A coluna chama-se 'DESTINO'
            for cidade, grupo in df.groupby('DESTINO'):
                
                # Ajuste: A coluna chama-se 'VALOR TABELA'
                taxa_entrega_media = grupo['VALOR TABELA'].mean() if 'VALOR TABELA' in grupo else 0.0
                
                # Ajuste: A coluna chama-se 'EMERGENCIAL' (comparando com 'NÃO' ou 'SIM')
                # Nota: Verifica se na tua planilha está 'SIM'/'NÃO' com acento
                foi_emergencial = (grupo['EMERGENCIAL'] == 'SIM').sum() > (grupo['EMERGENCIAL'] == 'NÃO').sum()
                multiplicador = 1.25 if foi_emergencial else 1.0
                
                restricoes = []
                # Ajuste: A coluna chama-se 'QUIMICO'
                if (grupo['QUIMICO'] == 'SIM').any():
                    restricoes.append("Exige licença para Produtos Químicos")

                self._regras_aprendidas[str(cidade).upper()] = RegraRegiao(
                    regiao=str(cidade).upper(),
                    taxa_entrega=float(taxa_entrega_media * 0.1),
                    multiplicador_urgencia=multiplicador,
                    restricoes=restricoes
                )
            print(f"🤖 Robô Minerador: Sucesso! Aprendi com {len(df)} registos do Excel.")
        except Exception as e:
            print(f"❌ Erro ao minerar planilha real: {e}. Usando dados de segurança.")
            self._carregar_dados_simulados_da_imagem()

    def _carregar_dados_simulados_da_imagem(self):
        """Caso não haja planilha real ainda, o robô usa os dados das tuas imagens."""
        # Dados baseados na imagem de Contagem-MG para Frutal-MG
        self._regras_aprendidas["FRUTAL"] = RegraRegiao(
            regiao="FRUTAL",
            taxa_entrega=12.00,  # Valor do Gris/Ad Valorem da imagem
            multiplicador_urgencia=1.0,
            restricoes=["Alíquota ICMS: 12%", "Entrega em Área Rural"]
        )
        self._regras_aprendidas["CONTAGEM"] = RegraRegiao(
            regiao="CONTAGEM",
            taxa_coleta=15.00,  # Valor Desp da imagem
            restricoes=["Distrito Industrial"]
        )

    def buscar_por_regiao(self, nome_regiao: str) -> RegraRegiao:
        # O robô busca na memória a cidade (em maiúsculas) que ele minerou
        nome_limpo = nome_regiao.upper().strip()
        return self._regras_aprendidas.get(nome_limpo, RegraRegiao(regiao=nome_limpo))