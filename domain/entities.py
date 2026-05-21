# domain/entities.py
from dataclasses import dataclass, field
from typing import List

@dataclass(frozen=True)
class RegraRegiao:  # Garante que diz class e não def!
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