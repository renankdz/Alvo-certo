# application/interfaces.py
from abc import ABC, abstractmethod
from domain.entities import RegraRegiao


class RegraRegiaoRepository(ABC):
    """Interface (Port) para buscar as 'manhas' de preço de cada região."""

    @abstractmethod
    def buscar_por_regiao(self, nome_regiao: str) -> RegraRegiao:
        pass
