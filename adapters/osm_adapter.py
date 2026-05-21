import logging
import time
from typing import List

import requests

from domain.entities import LeadIndustria


logger = logging.getLogger(__name__)


class OSMAdapter:
    def __init__(
        self,
        base_url: str = "https://nominatim.openstreetmap.org/search",
        user_agent: str = "AlvoCerto/2.0 (contato@alvocerto.com.br)",
        timeout: int = 10,
        intervalo_requisicoes: float = 1.1,
    ):
        self.base_url = base_url
        self.timeout = timeout
        self.intervalo_requisicoes = intervalo_requisicoes
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent,
            }
        )

    def buscar_empresas_por_cidade(
        self,
        cidade: str,
        categoria: str,
        limite: int = 10,
    ) -> List[LeadIndustria]:
        cidade_limpa = self._normalizar_cidade(cidade)

        params = {
            "q": f"{categoria} em {cidade_limpa}",
            "format": "json",
            "limit": limite,
            "addressdetails": 1,
            "countrycodes": "br",
        }

        try:
            time.sleep(self.intervalo_requisicoes)

            response = self.session.get(
                self.base_url,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()

            dados = response.json()
            return self._mapear_leads(dados, categoria)

        except requests.Timeout:
            logger.warning(
                "Timeout ao consultar OpenStreetMap para cidade=%s categoria=%s",
                cidade,
                categoria,
            )
            return []

        except requests.RequestException as exc:
            logger.exception("Erro HTTP ao consultar OpenStreetMap: %s", exc)
            return []

        except ValueError as exc:
            logger.exception("Resposta inválida do OpenStreetMap: %s", exc)
            return []

    def _normalizar_cidade(self, cidade: str) -> str:
        cidade_limpa = cidade.split("/")[0].strip()

        if not cidade_limpa:
            raise ValueError("Cidade não pode ser vazia.")

        return cidade_limpa

    def _mapear_leads(self, dados: list, categoria: str) -> List[LeadIndustria]:
        leads: List[LeadIndustria] = []

        for item in dados:
            lat = item.get("lat")
            lon = item.get("lon")
            display_name = item.get("display_name", "")

            if not lat or not lon or not display_name:
                continue

            leads.append(
                LeadIndustria(
                    nome_empresa=item.get("display_name", "empresa sem nome").split(
                        ","
                    )[0],
                    segmento=categoria.capitalize(),
                    latitude=float(lat),
                    longitude=float(lon),
                    probabilidade_fechar=0.65,
                    detalhes=item.get("display_name", ""),
                )
            )

        return leads
