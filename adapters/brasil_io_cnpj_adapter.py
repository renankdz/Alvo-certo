import os
import time
from typing import Any, Dict, List, Optional

import requests


class BrasilIOCNPJAdapter:
    def __init__(self):
        self.base_url = "https://brasil.io/api/dataset/socios-brasil/empresas/data/"
        self.token = os.getenv("BRASIL_IO_TOKEN", "").strip()
        self.timeout = 30
        self.intervalo_requisicao = 1.0
        self._ultima_requisicao = 0.0
        self.ultimo_erro = ""

    def token_configurado(self) -> bool:
        return bool(self.token)

    def buscar_empresas(
        self,
        termo: str = "",
        uf: str = "",
        limite: int = 50,
    ) -> List[Dict[str, Any]]:
        if not self.token_configurado():
            self.ultimo_erro = (
                "BRASIL_IO_TOKEN não configurado. "
                "Configure o token para usar a API real do Brasil.IO."
            )
            return []

        params = {
            "page_size": min(int(limite), 100),
        }

        if termo:
            params["search"] = termo  # type: ignore

        if uf:
            params["uf"] = uf.upper()  # type: ignore

        dados = self._get(params=params)

        if not dados:
            return []

        resultados = dados.get("results", [])

        return [self._normalizar_empresa(item) for item in resultados]

    def buscar_por_cnpj(self, cnpj: str) -> Optional[Dict[str, Any]]:
        if not self.token_configurado():
            self.ultimo_erro = (
                "BRASIL_IO_TOKEN não configurado. "
                "Configure o token para usar a API real do Brasil.IO."
            )
            return None

        cnpj_limpo = self._limpar_cnpj(cnpj)

        if not cnpj_limpo:
            return None

        params = {
            "cnpj": cnpj_limpo,
            "page_size": 1,
        }

        dados = self._get(params=params)

        if not dados:
            return None

        resultados = dados.get("results", [])

        if not resultados:
            return None

        return self._normalizar_empresa(resultados[0])

    def _get(self, params: Dict[str, Any]) -> Dict[str, Any]:
        self._respeitar_intervalo()
        self.ultimo_erro = ""

        headers = {
            "Accept": "application/json",
            "User-Agent": "AlvoCerto/1.0 projeto-academico-logtech",
            "Authorization": f"Token {self.token}",
        }

        try:
            response = requests.get(
                self.base_url,
                params=params,
                headers=headers,
                timeout=self.timeout,
            )

            if response.status_code == 401:
                self.ultimo_erro = (
                    "Brasil.IO retornou 401. Token ausente, inválido ou expirado."
                )
                return {}

            if response.status_code == 429:
                time.sleep(5)
                response = requests.get(
                    self.base_url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                )

            if response.status_code >= 400:
                self.ultimo_erro = (
                    f"Brasil.IO retornou HTTP {response.status_code}: "
                    f"{response.text[:300]}"
                )
                return {}

            return response.json()

        except requests.RequestException as erro:
            self.ultimo_erro = f"Erro de rede ao consultar Brasil.IO: {erro}"
            return {}

        except ValueError as erro:
            self.ultimo_erro = f"Resposta inválida do Brasil.IO: {erro}"
            return {}

    def _normalizar_empresa(self, item: Dict[str, Any]) -> Dict[str, Any]:
        cnpj = item.get("cnpj") or item.get("cnpj_basico") or ""

        razao_social = (
            item.get("razao_social")
            or item.get("razao_social_empresa")
            or item.get("nome")
            or item.get("empresa")
            or ""
        )

        nome_fantasia = item.get("nome_fantasia") or item.get("fantasia") or ""

        municipio = item.get("municipio") or item.get("cidade") or ""

        uf = item.get("uf") or item.get("estado") or ""

        cnae = (
            item.get("cnae")
            or item.get("cnae_fiscal")
            or item.get("cnae_principal")
            or ""
        )

        return {
            "cnpj": cnpj,
            "razao_social": razao_social,
            "nome_fantasia": nome_fantasia,
            "nome": nome_fantasia or razao_social,
            "nome_empresa": nome_fantasia or razao_social,
            "empresa": nome_fantasia or razao_social,
            "municipio": municipio,
            "cidade": municipio,
            "uf": uf,
            "estado": uf,
            "cnae": cnae,
            "porte": item.get("porte") or "",
            "situacao_cadastral": item.get("situacao_cadastral") or "",
            "origem": "Brasil.IO",
            "fonte": "Brasil.IO",
            "origem_enriquecimento": "Brasil.IO",
            "dados_brutos": item,
        }

    def _limpar_cnpj(self, cnpj: str) -> str:
        return "".join(caractere for caractere in str(cnpj) if caractere.isdigit())

    def _respeitar_intervalo(self) -> None:
        agora = time.time()
        diferenca = agora - self._ultima_requisicao

        if diferenca < self.intervalo_requisicao:
            time.sleep(self.intervalo_requisicao - diferenca)

        self._ultima_requisicao = time.time()
