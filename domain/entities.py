from dataclasses import dataclass, field
from typing import Any, Dict, List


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

    latitude: float = 0.0
    longitude: float = 0.0
    endereco: str = ""
    telefone: str = ""
    email: str = ""
    site: str = ""

    # Origem/fonte do lead
    fonte: str = "OpenStreetMap"
    origem: str = "OpenStreetMap"

    # Controle comercial
    status: str = "Novo"
    score_oportunidade: float = 0.0
    score_prioridade: float = 0.0
    probabilidade_fechar: float = 0.0
    detalhes: str = ""
    data_prospeccao: str = ""

    # Enriquecimento CNPJ/comercial
    cnpj: str = ""
    razao_social: str = ""
    nome_fantasia: str = ""
    cnae: str = ""
    porte: str = ""
    situacao_cadastral: str = ""
    origem_enriquecimento: str = ""
    observacoes_comerciais: str = ""

    # Campos auxiliares
    observacoes: str = ""
    tags_osm: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.fonte and self.origem:
            self.fonte = self.origem

        if not self.origem and self.fonte:
            self.origem = self.fonte

        if not self.score_oportunidade and self.score_prioridade:
            self.score_oportunidade = self.score_prioridade

        if not self.score_prioridade and self.score_oportunidade:
            self.score_prioridade = self.score_oportunidade

    @property
    def nome(self) -> str:
        return self.nome_empresa

    @property
    def empresa(self) -> str:
        return self.nome_empresa

    @property
    def uf(self) -> str:
        return self.estado

    @property
    def lat(self) -> float:
        return self.latitude

    @property
    def lon(self) -> float:
        return self.longitude
