from typing import Protocol, List

from domain.entities import LeadIndustria


class ProvedorLeadsGeograficos(Protocol):
    def buscar_empresas_por_cidade(
        self, cidade: str, categoria: str
    ) -> List[LeadIndustria]: ...
