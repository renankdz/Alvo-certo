# application/servico_prospeccao.py
from dataclasses import dataclass

@dataclass
class LeadIndustria:
    nome_empresa: str
    cidade: str
    segmento: str
    telefone: str
    decisor_linkedin: str
    probabilidade_fechar: str

class ServicoProspeccao:
    """Caso de uso para buscar e segmentar novos clientes na região alvo."""
    
    def __init__(self):
        # Lista simulando o robô a minerar o Google/LinkedIn na tua região
        self._leads_disponiveis = [
            LeadIndustria("Metalúrgica Alfa S.A.", "CONTAGEM", "Siderurgia", "(31) 98888-1111", "Carlos Silva (Gerente de Logística)", "ALTA 🔥"),
            LeadIndustria("Alimentos Frutal Ltda", "FRUTAL", "Alimentício", "(34) 97777-2222", "Mariana Costa (Diretora de Operações)", "ALTA 🔥"),
            LeadIndustria("Plásticos do Vale", "CONTAGEM", "Químico/Plásticos", "(31) 96666-3333", "Roberto Souza (Supervisor de Frota)", "MÉDIA ⚡"),
            LeadIndustria("Cervejaria Real Regional", "FRUTAL", "Bebidas", "(34) 95555-4444", "Ana Paula (Compradora de Fretes)", "ALTA 🔥")
        ]

    def executar_prospeccao(self, cidade_alvo: str) -> list:
        """Filtra as indústrias encontradas com base na cidade que tu digitares."""
        cidade_limpa = cidade_alvo.upper().strip()
        
        # O robô filtra as indústrias que encaixam na região que a tua empresa já atende
        return [lead for lead in self._leads_disponiveis if lead.cidade == cidade_limpa]