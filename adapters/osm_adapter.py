import os
import time
from typing import Any, Dict, List, Optional

import requests

from adapters.cache_cidades_repository import CacheCidadesRepository

import unicodedata
class OSMAdapter:
    def __init__(self):
        self.cache_cidades = CacheCidadesRepository()

        self.nominatim_url = "https://nominatim.openstreetmap.org/search"
        self.overpass_url = "https://overpass-api.de/api/interpreter"

        self.user_agent = os.getenv(
            "ALVO_CERTO_USER_AGENT",
            "AlvoCerto/1.0 projeto-academico-logtech",
        )

        self.timeout_requisicao = 30
        self._ultima_requisicao_nominatim = 0.0

    def _normalizar_segmento(self, segmento: str) -> str:
        texto = str(segmento).strip().lower()
        texto = unicodedata.normalize("NFKD", texto)

        return "".join(
            caractere
            for caractere in texto
            if not unicodedata.combining(caractere)
        )
    
    def geocodificar_cidade(
        self,
        cidade: str,
        uf: str = "",
        pais: str = "Brasil",
    ) -> Optional[Dict[str, Any]]:
        resultado_cache = self.cache_cidades.obter_geocoding(
            cidade=cidade,
            uf=uf,
            pais=pais,
        )

        if resultado_cache:
            return resultado_cache

        self._respeitar_limite_nominatim()

        consulta = ", ".join(
            parte for parte in [cidade, uf, pais] if parte and parte.strip()
        )

        params = {
            "q": consulta,
            "format": "json",
            "limit": 1,
            "addressdetails": 1,
        }

        response = requests.get(
            self.nominatim_url,
            params=params,
            headers=self._headers_osm(),
            timeout=self.timeout_requisicao,
        )

        response.raise_for_status()

        dados = response.json()

        if not dados:
            self.cache_cidades.salvar_geocoding(
                cidade=cidade,
                uf=uf,
                pais=pais,
                resultado=None,
            )
            return None

        primeiro_resultado = dados[0]

        resultado = {
            "cidade": cidade,
            "uf": uf,
            "estado": uf,
            "pais": pais,
            "lat": float(primeiro_resultado["lat"]),
            "lon": float(primeiro_resultado["lon"]),
            "latitude": float(primeiro_resultado["lat"]),
            "longitude": float(primeiro_resultado["lon"]),
            "display_name": primeiro_resultado.get("display_name"),
            "boundingbox": primeiro_resultado.get("boundingbox"),
            "osm_type": primeiro_resultado.get("osm_type"),
            "osm_id": primeiro_resultado.get("osm_id"),
        }

        self.cache_cidades.salvar_geocoding(
            cidade=cidade,
            uf=uf,
            pais=pais,
            resultado=resultado,
        )

        return resultado

    def buscar_leads_industriais(
        self,
        cidade: str,
        uf: str = "",
        segmento: str = "industria",
        raio_metros: int = 15000,
        limite: int = 50,
    ) -> List[Dict[str, Any]]:
        localizacao = self.geocodificar_cidade(
            cidade=cidade,
            uf=uf,
            pais="Brasil",
        )

        if not localizacao:
            return []

        lat = localizacao["lat"]
        lon = localizacao["lon"]

        query_overpass = self._montar_query_overpass(
            lat=lat,
            lon=lon,
            raio_metros=raio_metros,
            segmento=segmento,
        )

        payload_cache = {
            "tipo": "busca_leads_industriais",
            "cidade": cidade,
            "uf": uf,
            "segmento": segmento,
            "raio_metros": raio_metros,
            "lat": lat,
            "lon": lon,
        }

        dados_overpass = self.buscar_overpass_com_cache(
            query_overpass=query_overpass,
            payload_cache=payload_cache,
        )

        leads = self._converter_overpass_para_leads(
            dados_overpass=dados_overpass,
            cidade=cidade,
            uf=uf,
            segmento=segmento,
        )

        return leads[:limite]

    def buscar_overpass_com_cache(
        self,
        query_overpass: str,
        payload_cache: Dict[str, Any],
    ) -> Any:
        resultado_cache = self.cache_cidades.obter_overpass(payload_cache)

        if resultado_cache is not None:
            return resultado_cache

        resultado = self._executar_overpass_com_retry(query_overpass)

        self.cache_cidades.salvar_overpass(
            payload_consulta=payload_cache,
            resultado=resultado,
        )

        return resultado

    def _executar_overpass_com_retry(
        self,
        query_overpass: str,
        max_tentativas: int = 3,
    ) -> Any:
        ultimo_erro = None

        for tentativa in range(1, max_tentativas + 1):
            try:
                response = requests.post(
                    self.overpass_url,
                    data={"data": query_overpass},
                    headers=self._headers_osm(),
                    timeout=self.timeout_requisicao,
                )

                if response.status_code in (429, 504):
                    espera = tentativa * 5
                    time.sleep(espera)
                    continue

                response.raise_for_status()

                return response.json()

            except requests.RequestException as erro:
                ultimo_erro = erro
                espera = tentativa * 3
                time.sleep(espera)

        raise RuntimeError(
            f"Falha ao consultar Overpass após {max_tentativas} tentativas."
        ) from ultimo_erro

    def _montar_query_overpass(
        self,
        lat: float,
        lon: float,
        raio_metros: int,
        segmento: str,
    ) -> str:
        filtros = self._obter_filtros_segmento(segmento)

        filtros_formatados = "\n".join(
            f'  node(around:{raio_metros},{lat},{lon}){filtro};\n'
            f'  way(around:{raio_metros},{lat},{lon}){filtro};\n'
            f'  relation(around:{raio_metros},{lat},{lon}){filtro};'
            for filtro in filtros
        )

        query = f"""
[out:json][timeout:30];
(
{filtros_formatados}
);
out center tags;
"""

        return query

    def _obter_filtros_segmento(self, segmento: str) -> List[str]:
        segmento_normalizado = self._normalizar_segmento(segmento)

        filtros_por_segmento = {
            "industria": [
                '["landuse"="industrial"]',
                '["industrial"]',
                '["man_made"="works"]',
                '["building"="industrial"]',
                '["craft"]',
                '["office"="company"]',
            ],
            "industrial": [
                '["landuse"="industrial"]',
                '["industrial"]',
                '["man_made"="works"]',
                '["building"="industrial"]',
                '["craft"]',
                '["office"="company"]',
            ],
            "alimentos": [
                '["industrial"="food"]',
                '["craft"="brewery"]',
                '["craft"="bakery"]',
                '["shop"="wholesale"]',
                '["office"="company"]',
            ],
            "bebidas": [
                '["craft"="brewery"]',
                '["industrial"="brewery"]',
                '["industrial"="beverages"]',
                '["office"="company"]',
            ],
            "farmaceutica": [
                '["industrial"="pharmaceutical"]',
                '["healthcare"]',
                '["office"="company"]',
            ],
            "quimica": [
                '["industrial"="chemical"]',
                '["man_made"="works"]',
                '["office"="company"]',
            ],
            "metalurgica": [
                '["industrial"="metal"]',
                '["craft"="metal_construction"]',
                '["man_made"="works"]',
                '["office"="company"]',
            ],
            "logistica": [
                '["amenity"="warehouse"]',
                '["building"="warehouse"]',
                '["industrial"="logistics"]',
                '["office"="logistics"]',
                '["office"="company"]',
            ],
        }

        return filtros_por_segmento.get(
            segmento_normalizado,
            filtros_por_segmento["industria"],
        )
        
    def _converter_overpass_para_leads(
        self,
        dados_overpass: Dict[str, Any],
        cidade: str,
        uf: str,
        segmento: str,
    ) -> List[Dict[str, Any]]:
        elementos = dados_overpass.get("elements", [])
        leads = []

        ids_processados = set()

        for elemento in elementos:
            osm_id = elemento.get("id")
            osm_type = elemento.get("type")
            chave_osm = f"{osm_type}:{osm_id}"

            if chave_osm in ids_processados:
                continue

            ids_processados.add(chave_osm)

            tags = elemento.get("tags", {})

            nome = (
                tags.get("name")
                or tags.get("brand")
                or tags.get("operator")
                or tags.get("official_name")
            )

            if not nome:
                continue

            latitude = elemento.get("lat")
            longitude = elemento.get("lon")

            if latitude is None or longitude is None:
                centro = elemento.get("center", {})
                latitude = centro.get("lat")
                longitude = centro.get("lon")

            endereco = self._montar_endereco(tags)
            telefone = tags.get("phone") or tags.get("contact:phone")
            email = tags.get("email") or tags.get("contact:email")
            site = tags.get("website") or tags.get("contact:website")

            lead = {
                "nome": nome,
                "nome_empresa": nome,
                "empresa": nome,
                "razao_social": nome,
                "cidade": cidade,
                "uf": uf,
                "estado": uf,
                "segmento": segmento,
                "categoria": segmento,
                "latitude": latitude,
                "longitude": longitude,
                "lat": latitude,
                "lon": longitude,
                "endereco": endereco,
                "telefone": telefone,
                "email": email,
                "site": site,
                "website": site,
                "origem": "OpenStreetMap",
                "fonte": "OpenStreetMap",
                "osm_id": osm_id,
                "osm_type": osm_type,
                "tags_osm": tags,
            }

            leads.append(lead)

        return leads

    def _montar_endereco(self, tags: Dict[str, Any]) -> str:
        partes = [
            tags.get("addr:street"),
            tags.get("addr:housenumber"),
            tags.get("addr:suburb"),
            tags.get("addr:city"),
            tags.get("addr:state"),
            tags.get("addr:postcode"),
        ]

        return ", ".join(str(parte) for parte in partes if parte)

    def _headers_osm(self) -> Dict[str, str]:
        return {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }

    def _respeitar_limite_nominatim(self) -> None:
        agora = time.time()
        diferenca = agora - self._ultima_requisicao_nominatim

        intervalo_minimo = 1.1

        if diferenca < intervalo_minimo:
            time.sleep(intervalo_minimo - diferenca)

        self._ultima_requisicao_nominatim = time.time()

    # Aliases de compatibilidade

    def buscar_leads(
        self,
        cidade: str,
        uf: str = "",
        segmento: str = "industria",
        raio_metros: int = 15000,
        limite: int = 50,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        return self.buscar_empresas_por_cidade(
            cidade=cidade,
            uf=uf,
            segmento=segmento,
            raio_metros=raio_metros,
            limite=limite,
            **kwargs,
        )

    def buscar_industrias(
        self,
        cidade: str,
        uf: str = "",
        segmento: str = "industria",
        raio_metros: int = 15000,
        limite: int = 50,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        return self.buscar_empresas_por_cidade(
            cidade=cidade,
            uf=uf,
            segmento=segmento,
            raio_metros=raio_metros,
            limite=limite,
            **kwargs,
        )

    def buscar_empresas(
        self,
        cidade: str,
        uf: str = "",
        segmento: str = "industria",
        raio_metros: int = 15000,
        limite: int = 50,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        return self.buscar_empresas_por_cidade(
            cidade=cidade,
            uf=uf,
            segmento=segmento,
            raio_metros=raio_metros,
            limite=limite,
            **kwargs,
        )

    def buscar_empresas_por_cidade(
        self,
        cidade: str,
        uf: str = "",
        segmento: str = "industria",
        raio_metros: int = 15000,
        limite: int = 50,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """
        Método usado por application/servico_busca_leads.py.

        Mantém compatibilidade com o nome esperado pelo serviço e usa
        internamente o fluxo novo com cache de geocodificação e Overpass.
        """

        ufs_brasil = {
            "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO",
            "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
            "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
        }

        uf = kwargs.get("uf", uf)
        uf = kwargs.get("estado", uf)

        segmento = kwargs.get("segmento", segmento)
        segmento = kwargs.get("tipo", segmento)
        segmento = kwargs.get("categoria", segmento)
        segmento = kwargs.get("termo_busca", segmento)
        segmento = kwargs.get("busca", segmento)

        if uf and str(uf).upper() not in ufs_brasil and segmento == "industria":
            segmento = uf
            uf = ""

        if "raio_metros" in kwargs:
            raio_metros = int(kwargs["raio_metros"])

        if "raio" in kwargs:
            raio_valor = float(kwargs["raio"])
            if raio_valor <= 100:
                raio_metros = int(raio_valor * 1000)
            else:
                raio_metros = int(raio_valor)

        if "raio_km" in kwargs:
            raio_metros = int(float(kwargs["raio_km"]) * 1000)

        if "limite" in kwargs:
            limite = int(kwargs["limite"])

        if "max_resultados" in kwargs:
            limite = int(kwargs["max_resultados"])

        if "quantidade" in kwargs:
            limite = int(kwargs["quantidade"])

        return self.buscar_leads_industriais(
            cidade=cidade,
            uf=uf,
            segmento=segmento,
            raio_metros=raio_metros,
            limite=limite,
        )