from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass(frozen=True)
class RegraRegiao:
    regiao: str
    taxa_coleta: float = 0.0
    taxa_entrega: float = 0.0
    multiplicador_urgencia: float = 1.0
    restricoes: List[str] = field(default_factory=list)


@dataclass
class Carga:
    peso_kg: float
    volume_m3: float
    valor_mercadoria: float
    tipo_produto: str


@dataclass
class SolicitacaoCotacao:
    id_solicitacao: str
    cliente_id: str
    origem_regiao: str
    destino_regiao: str
    carga: Carga
    urgente: bool = False


@dataclass
class LeadIndustria:
    nome_empresa: str
    segmento: str
    cidade: str
    estado: str
    latitude: float
    longitude: float
    endereco: str = ""
    telefone: str = ""
    email: str = ""
    site: str = ""
    fonte: str = "OpenStreetMap"
    status: str = "Novo"
    score_oportunidade: float = 0.0
    probabilidade_fechar: float = 0.0
    detalhes: str = ""
    data_prospeccao: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    @property
    def nome(self) -> str:
        return self.nome_empresa

    @property
    def lat(self) -> float:
        return self.latitude

    @property
    def lon(self) -> float:
        return self.longitude