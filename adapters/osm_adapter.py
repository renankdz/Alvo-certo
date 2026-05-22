import time
from typing import Any

import requests

from domain.entities import LeadIndustria


class OSMAdapter:
    def __init__(self):
        self.nominatim_url = "https://nominatim.openstreetmap.org/search"
        self.overpass_url = "https://overpass-api.de/api/interpreter"

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "AlvoCerto/2.0 (contato@alvocerto.com.br)",
            }
        )

    def buscar_empresas_por_cidade(
        self,
        cidade: str,
        categoria: str,
        limite: int = 20,
    ) -> list[LeadIndustria]:
        bbox = self._obter_bbox_cidade(cidade)

        if not bbox:
            print(f"⚠️ Cidade não localizada: {cidade}")
            return []

        elementos = self._buscar_no_overpass(
            bbox=bbox,
            categoria=categoria,
        )

        leads: list[LeadIndustria] = []

        for item in elementos:
            lead = self._converter_elemento_para_lead(
                item=item,
                cidade=cidade,
                categoria=categoria,
            )

            if lead:
                leads.append(lead)

        leads = self._remover_duplicados(leads)
        leads = self._ordenar_por_qualidade(leads)

        return leads[:limite]

    def _obter_bbox_cidade(
        self,
        cidade: str,
    ) -> tuple[float, float, float, float] | None:
        params = {
            "q": cidade,
            "format": "json",
            "limit": 1,
            "countrycodes": "br",
        }

        try:
            response = self.session.get(
                self.nominatim_url,
                params=params,
                timeout=15,
            )
            response.raise_for_status()

            dados = response.json()

            if not dados:
                return None

            bbox = dados[0]["boundingbox"]

            south = float(bbox[0])
            north = float(bbox[1])
            west = float(bbox[2])
            east = float(bbox[3])

            time.sleep(1.1)

            return south, west, north, east

        except Exception as erro:
            print(f"❌ Erro ao localizar cidade: {erro}")
            return None

    def _buscar_no_overpass(
        self,
        bbox: tuple[float, float, float, float],
        categoria: str,
    ) -> list[dict[str, Any]]:
        south, west, north, east = bbox
        filtros = self._montar_filtros_overpass(categoria)

        blocos = []

        for filtro in filtros:
            blocos.append(f"node{filtro}({south},{west},{north},{east});")
            blocos.append(f"way{filtro}({south},{west},{north},{east});")
            blocos.append(f"relation{filtro}({south},{west},{north},{east});")

        query = f"""
        [out:json][timeout:35];
        (
            {' '.join(blocos)}
        );
        out center tags;
        """

        try:
            response = self.session.post(
                self.overpass_url,
                data={"data": query},
                timeout=50,
            )
            response.raise_for_status()

            dados = response.json()
            time.sleep(1.1)

            return dados.get("elements", [])

        except Exception as erro:
            print(f"❌ Erro ao consultar Overpass API: {erro}")
            return []

    def _montar_filtros_overpass(self, categoria: str) -> list[str]:
        categoria_normalizada = categoria.lower().strip()

        filtros = {
            "indústrias": [
                '["name"~"industria|indústria|fabrica|fábrica|industrial",i]',
                '["man_made"="works"]["name"]',
                '["industrial"]["name"]',
            ],
            "indústria": [
                '["name"~"industria|indústria|fabrica|fábrica|industrial",i]',
                '["man_made"="works"]["name"]',
                '["industrial"]["name"]',
            ],
            "industria": [
                '["name"~"industria|indústria|fabrica|fábrica|industrial",i]',
                '["man_made"="works"]["name"]',
                '["industrial"]["name"]',
            ],
            "fábricas": [
                '["name"~"fabrica|fábrica|industria|indústria|industrial",i]',
                '["man_made"="works"]["name"]',
                '["industrial"]["name"]',
            ],
            "transportadoras": [
                '["name"~"transportadora|transportes|transporte|cargas|logistica|logística",i]',
                '["office"="logistics"]["name"]',
                '["industrial"="logistics"]["name"]',
            ],
            "distribuidoras": [
                '["name"~"distribuidora|distribuicao|distribuição|atacado|atacadista",i]',
                '["shop"="wholesale"]["name"]',
                '["industrial"="warehouse"]["name"]',
            ],
            "operadores logísticos": [
                '["name"~"logistica|logística|armazenagem|operador logistico|operador logístico|warehouse",i]',
                '["office"="logistics"]["name"]',
                '["industrial"="warehouse"]["name"]',
            ],
            "centros de distribuição": [
                '["name"~"centro de distribuicao|centro de distribuição|armazenagem|galpao|galpão|warehouse",i]',
                '["industrial"="warehouse"]["name"]',
                '["building"="warehouse"]["name"]',
            ],
            "metalúrgicas": [
                '["name"~"metalurgica|metalúrgica|usinagem|siderurgica|siderúrgica|metal",i]',
                '["industrial"="metal"]["name"]',
                '["craft"="metal_construction"]["name"]',
            ],
            "indústrias de alimentos": [
                '["name"~"alimentos|alimenticia|alimentícia|frigorifico|frigorífico|laticinio|laticínio|food",i]',
                '["industrial"="food"]["name"]',
            ],
            "bebidas": [
                '["name"~"bebidas|cervejaria|refrigerante|agua mineral|água mineral|brewery",i]',
                '["craft"="brewery"]["name"]',
            ],
            "embalagens": [
                '["name"~"embalagem|embalagens|packaging|papelao|papelão|plastico|plástico",i]',
                '["industrial"="packaging"]["name"]',
            ],
            "atacadistas": [
                '["name"~"atacado|atacadista|distribuidora|wholesale",i]',
                '["shop"="wholesale"]["name"]',
            ],
        }

        return filtros.get(
            categoria_normalizada,
            [
                f'["name"~"{categoria}",i]',
            ],
        )

    def _converter_elemento_para_lead(
        self,
        item: dict[str, Any],
        cidade: str,
        categoria: str,
    ) -> LeadIndustria | None:
        tags = item.get("tags", {})
        nome_empresa = str(tags.get("name", "")).strip()

        if not nome_empresa:
            return None

        if not self._nome_parece_empresa(nome_empresa):
            return None

        latitude = item.get("lat")
        longitude = item.get("lon")

        if latitude is None or longitude is None:
            centro = item.get("center", {})
            latitude = centro.get("lat")
            longitude = centro.get("lon")

        if latitude is None or longitude is None:
            return None

        cidade_nome, estado_nome = self._separar_cidade_estado(cidade)
        endereco = self._montar_endereco(tags)

        telefone = self._extrair_primeiro_valor(
            tags,
            [
                "contact:phone",
                "phone",
                "mobile",
                "contact:mobile",
            ],
        )

        email = self._extrair_primeiro_valor(
            tags,
            [
                "contact:email",
                "email",
            ],
        )

        site = self._extrair_primeiro_valor(
            tags,
            [
                "contact:website",
                "website",
                "url",
            ],
        )

        score = self._calcular_score(categoria, tags)

        return LeadIndustria(
            nome_empresa=nome_empresa,
            segmento=categoria,
            cidade=cidade_nome,
            estado=estado_nome,
            latitude=float(latitude),
            longitude=float(longitude),
            endereco=endereco,
            telefone=telefone,
            email=email,
            site=site,
            fonte="OpenStreetMap/Overpass",
            status="Novo",
            score_oportunidade=score,
            probabilidade_fechar=score / 100,
            detalhes=endereco,
        )

    def _nome_parece_empresa(self, nome: str) -> bool:
        texto = nome.upper().strip()

        bloqueados = [
            "DISTRITO INDUSTRIAL",
            "PARQUE INDUSTRIAL",
            "PARQUE DAS INDÚSTRIAS",
            "PARQUE DAS INDUSTRIAS",
            "CIDADE INDUSTRIAL",
            "ZONA INDUSTRIAL",
            "ÁREA INDUSTRIAL",
            "AREA INDUSTRIAL",
            "BAIRRO",
            "ROTATÓRIA",
            "ROTATORIA",
            "RUA ",
            "AVENIDA ",
            "ESTRADA ",
            "PONTO COLETA",
            "CORREIOS",
            "GARAGEM",
        ]

        if any(bloqueado in texto for bloqueado in bloqueados):
            return False

        indicadores_empresa = [
            "LTDA",
            "S/A",
            "SA",
            "EIRELI",
            "ME",
            "INDUSTRIA",
            "INDÚSTRIA",
            "COMERCIO",
            "COMÉRCIO",
            "TRANSPORTES",
            "TRANSPORTADORA",
            "LOGISTICA",
            "LOGÍSTICA",
            "DISTRIBUIDORA",
            "ALIMENTOS",
            "METALURGICA",
            "METALÚRGICA",
            "EMBALAGENS",
            "CARGAS",
        ]

        if any(indicador in texto for indicador in indicadores_empresa):
            return True

        palavras = texto.split()

        return len(palavras) >= 2

    def _extrair_primeiro_valor(
        self,
        tags: dict[str, Any],
        chaves: list[str],
    ) -> str:
        for chave in chaves:
            valor = tags.get(chave)

            if valor:
                return str(valor).strip()

        return ""

    def _montar_endereco(self, tags: dict[str, Any]) -> str:
        partes = [
            tags.get("addr:street", ""),
            tags.get("addr:housenumber", ""),
            tags.get("addr:suburb", ""),
            tags.get("addr:city", ""),
            tags.get("addr:state", ""),
        ]

        endereco = ", ".join([parte for parte in partes if parte])

        if endereco:
            return endereco

        return tags.get("description", "") or tags.get("operator", "") or ""

    def _separar_cidade_estado(self, cidade: str) -> tuple[str, str]:
        partes = [parte.strip() for parte in cidade.split(",")]

        if len(partes) >= 2:
            return partes[0].upper(), partes[1].upper()

        return cidade.upper().strip(), ""

    def _calcular_score(self, categoria: str, tags: dict[str, Any]) -> float:
        texto = " ".join(
            [
                categoria,
                str(tags.get("name", "")),
                str(tags.get("industrial", "")),
                str(tags.get("office", "")),
                str(tags.get("shop", "")),
                str(tags.get("building", "")),
                str(tags.get("landuse", "")),
            ]
        ).upper()

        score = 35.0

        palavras_fortes = [
            "INDUSTRIA",
            "INDÚSTRIA",
            "FABRICA",
            "FÁBRICA",
            "DISTRIBUIDORA",
            "LOGISTICA",
            "LOGÍSTICA",
            "TRANSPORTADORA",
            "WAREHOUSE",
            "INDUSTRIAL",
            "ATACADO",
            "ARMAZENAGEM",
            "METALURGICA",
            "METALÚRGICA",
        ]

        for palavra in palavras_fortes:
            if palavra in texto:
                score += 7

        if tags.get("contact:email") or tags.get("email"):
            score += 18

        if tags.get("contact:phone") or tags.get("phone"):
            score += 12

        if tags.get("contact:website") or tags.get("website") or tags.get("url"):
            score += 10

        if tags.get("addr:street") or tags.get("addr:city"):
            score += 6

        return min(score, 100.0)

    def _remover_duplicados(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        vistos = set()
        unicos = []

        for lead in leads:
            chave = (
                lead.nome_empresa.upper().strip(),
                round(lead.latitude, 5),
                round(lead.longitude, 5),
            )

            if chave in vistos:
                continue

            vistos.add(chave)
            unicos.append(lead)

        return unicos

    def _ordenar_por_qualidade(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        return sorted(
            leads,
            key=lambda lead: (
                bool(lead.email),
                bool(lead.telefone),
                bool(lead.site),
                lead.score_oportunidade,
            ),
            reverse=True,
        )