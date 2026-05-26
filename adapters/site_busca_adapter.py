import re
import unicodedata
import time
from urllib.parse import urlparse

import requests


class SiteBuscaAdapter:
    def __init__(self):
        self.session = requests.Session()
        self.intervalo_requisicao = 0.5
        self._ultima_requisicao = 0.0
        self.session.headers.update(
            {
                "User-Agent": "AlvoCertoBot/1.0 (contato@alvocerto.com.br)",
            }
        )

    def _respeitar_rate_limit(self) -> None:
        agora = time.time()
        diferenca = agora - self._ultima_requisicao

        if diferenca < self.intervalo_requisicao:
            time.sleep(self.intervalo_requisicao - diferenca)

        self._ultima_requisicao = time.time()

    def descobrir_site_provavel(self, nome_empresa: str) -> str:
        nomes_teste = self._gerar_slugs_empresa(nome_empresa)

        dominios = []

        for slug in nomes_teste:
            dominios.extend(
                [
                    f"https://www.{slug}.com.br",
                    f"https://{slug}.com.br",
                    f"https://www.{slug}.com",
                    f"https://{slug}.com",
                ]
            )

        for dominio in dominios:
            if self._site_responde(dominio):
                return dominio

        return ""

    def _gerar_slugs_empresa(self, nome_empresa: str) -> list[str]:
        nome = self._normalizar_nome(nome_empresa)

        palavras_remover = {
            "ltda",
            "sa",
            "s/a",
            "me",
            "eireli",
            "industria",
            "indústria",
            "comercio",
            "comércio",
            "transportes",
            "transportadora",
            "logistica",
            "logística",
            "distribuidora",
            "grupo",
            "brasil",
        }

        palavras = [
            palavra
            for palavra in nome.split()
            if palavra and palavra not in palavras_remover
        ]

        slugs = []

        if palavras:
            slugs.append("".join(palavras))

        if len(palavras) >= 2:
            slugs.append("".join(palavras[:2]))

        if len(palavras) >= 1:
            slugs.append(palavras[0])

        return list(dict.fromkeys(slugs))

    def _normalizar_nome(self, nome: str) -> str:
        texto = str(nome).lower().strip()
        texto = unicodedata.normalize("NFKD", texto)
        texto = texto.encode("ascii", errors="ignore").decode("utf-8")
        texto = re.sub(r"[^a-z0-9\s]", " ", texto)
        texto = re.sub(r"\s+", " ", texto)
        return texto.strip()

    def _site_responde(self, url: str) -> bool:
        try:
            response = self.session.get(
                url,
                timeout=8,
                allow_redirects=True,
            )

            if response.status_code >= 400:
                return False

            parsed = urlparse(response.url)

            if not parsed.netloc:
                return False

            content_type = response.headers.get("Content-Type", "").lower()

            return "text/html" in content_type

        except requests.RequestException:
            return False
