import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


class SiteContatoAdapter:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "AlvoCertoBot/1.0 (contato@alvocerto.com.br)",
            }
        )

    def extrair_contatos(self, site: str) -> dict:
        site_normalizado = self._normalizar_url(site)

        if not site_normalizado:
            return {
                "email": "",
                "telefone": "",
                "site": site,
                "paginas_analisadas": [],
            }

        paginas_para_tentar = self._montar_paginas_para_tentar(site_normalizado)

        emails_encontrados = set()
        telefones_encontrados = set()
        paginas_analisadas = []

        for pagina in paginas_para_tentar:
            html = self._baixar_html(pagina)

            if not html:
                continue

            paginas_analisadas.append(pagina)

            emails_encontrados.update(self._extrair_emails(html))
            telefones_encontrados.update(self._extrair_telefones(html))

            if emails_encontrados and telefones_encontrados:
                break

        return {
            "email": self._escolher_melhor_email(emails_encontrados),
            "telefone": self._escolher_melhor_telefone(telefones_encontrados),
            "site": site_normalizado,
            "paginas_analisadas": paginas_analisadas,
        }

    def _normalizar_url(self, site: str) -> str:
        if not site:
            return ""

        site = str(site).strip()

        if not site:
            return ""

        if not site.startswith(("http://", "https://")):
            site = f"https://{site}"

        parsed = urlparse(site)

        if not parsed.netloc:
            return ""

        return site.rstrip("/")

    def _montar_paginas_para_tentar(self, site: str) -> list[str]:
        caminhos = [
            "",
            "/contato",
            "/contatos",
            "/fale-conosco",
            "/fale_conosco",
            "/contact",
            "/contact-us",
            "/sobre",
            "/empresa",
        ]

        return [urljoin(site, caminho) for caminho in caminhos]

    def _baixar_html(self, url: str) -> str:
        try:
            response = self.session.get(
                url,
                timeout=10,
                allow_redirects=True,
            )

            content_type = response.headers.get("Content-Type", "").lower()

            if response.status_code >= 400:
                return ""

            if "text/html" not in content_type:
                return ""

            return response.text

        except requests.RequestException:
            return ""

    def _extrair_emails(self, html: str) -> set[str]:
        soup = BeautifulSoup(html, "html.parser")
        texto = soup.get_text(" ", strip=True)

        candidatos = set()

        candidatos.update(
            re.findall(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                texto,
            )
        )

        for link in soup.find_all("a", href=True):
            href = link["href"]

            if href.startswith("mailto:"):
                email = href.replace("mailto:", "").split("?")[0].strip()
                candidatos.add(email)

        return {
            email.lower()
            for email in candidatos
            if self._email_parece_valido(email)
        }

    def _extrair_telefones(self, html: str) -> set[str]:
        soup = BeautifulSoup(html, "html.parser")
        texto = soup.get_text(" ", strip=True)

        candidatos = set()

        padroes = [
            r"\(?\d{2}\)?\s?\d{4,5}-?\d{4}",
            r"\+55\s?\(?\d{2}\)?\s?\d{4,5}-?\d{4}",
        ]

        for padrao in padroes:
            candidatos.update(re.findall(padrao, texto))

        for link in soup.find_all("a", href=True):
            href = link["href"]

            if href.startswith("tel:"):
                telefone = href.replace("tel:", "").strip()
                candidatos.add(telefone)

            if "wa.me/" in href:
                telefone = href.split("wa.me/")[-1].split("?")[0].strip()
                candidatos.add(telefone)

        return {
            self._limpar_telefone(telefone)
            for telefone in candidatos
            if self._telefone_parece_valido(telefone)
        }

    def _email_parece_valido(self, email: str) -> bool:
        email = email.lower().strip()

        bloqueados = [
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".gif",
            "example@",
            "email@",
            "teste@",
            "test@",
            "sentry.io",
            "wixpress.com",
        ]

        return not any(item in email for item in bloqueados)

    def _telefone_parece_valido(self, telefone: str) -> bool:
        numeros = re.sub(r"\D", "", telefone)
        return 10 <= len(numeros) <= 13

    def _limpar_telefone(self, telefone: str) -> str:
        telefone = telefone.strip()
        telefone = re.sub(r"\s+", " ", telefone)
        return telefone

    def _escolher_melhor_email(self, emails: set[str]) -> str:
        if not emails:
            return ""

        prioridades = [
            "comercial",
            "vendas",
            "contato",
            "atendimento",
            "sac",
            "logistica",
            "logística",
        ]

        lista = sorted(emails)

        for prioridade in prioridades:
            for email in lista:
                if prioridade in email:
                    return email

        return lista[0]

    def _escolher_melhor_telefone(self, telefones: set[str]) -> str:
        if not telefones:
            return ""

        return sorted(telefones)[0]