import hashlib
import json
import os
import re
import tempfile
import unicodedata
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, Optional


class CacheCidadesRepository:
    def __init__(
        self,
        caminho_cache: str = "data/cache_cidades.json",
        ttl_geocoding_dias: int = 365,
        ttl_overpass_dias: int = 30,
    ) -> None:
        self.caminho_cache = Path(caminho_cache)
        self.ttl_geocoding_dias = ttl_geocoding_dias
        self.ttl_overpass_dias = ttl_overpass_dias
        self._dados = self._carregar()

    def obter_geocoding(
        self,
        cidade: str,
        uf: str = "",
        pais: str = "Brasil",
    ) -> Optional[Dict[str, Any]]:
        payload = self._payload_geocoding(cidade, uf, pais)
        chave = self._gerar_chave(payload)

        item = self._dados.get("geocoding", {}).get(chave)

        if not item:
            return None

        if self._expirado(item, self.ttl_geocoding_dias):
            return None

        return item.get("valor")

    def salvar_geocoding(
        self,
        cidade: str,
        uf: str = "",
        pais: str = "Brasil",
        resultado: Optional[Dict[str, Any]] = None,
    ) -> None:
        payload = self._payload_geocoding(cidade, uf, pais)
        chave = self._gerar_chave(payload)

        self._dados.setdefault("geocoding", {})[chave] = {
            "criado_em": self._agora_iso(),
            "payload": payload,
            "valor": resultado,
        }

        self._salvar()

    def obter_overpass(self, payload_consulta: Dict[str, Any]) -> Optional[Any]:
        payload = self._normalizar_payload(payload_consulta)
        chave = self._gerar_chave(payload)

        item = self._dados.get("overpass", {}).get(chave)

        if not item:
            return None

        if self._expirado(item, self.ttl_overpass_dias):
            return None

        return item.get("valor")

    def salvar_overpass(self, payload_consulta: Dict[str, Any], resultado: Any) -> None:
        payload = self._normalizar_payload(payload_consulta)
        chave = self._gerar_chave(payload)

        self._dados.setdefault("overpass", {})[chave] = {
            "criado_em": self._agora_iso(),
            "payload": payload,
            "valor": resultado,
        }

        self._salvar()

    def limpar_expirados(self) -> None:
        self._dados["geocoding"] = {
            chave: item
            for chave, item in self._dados.get("geocoding", {}).items()
            if not self._expirado(item, self.ttl_geocoding_dias)
        }

        self._dados["overpass"] = {
            chave: item
            for chave, item in self._dados.get("overpass", {}).items()
            if not self._expirado(item, self.ttl_overpass_dias)
        }

        self._salvar()

    def _carregar(self) -> Dict[str, Any]:
        if not self.caminho_cache.exists():
            return self._estrutura_vazia()

        try:
            with self.caminho_cache.open("r", encoding="utf-8") as arquivo:
                dados = json.load(arquivo)

            if not isinstance(dados, dict):
                return self._estrutura_vazia()

            dados.setdefault("versao", 1)
            dados.setdefault("geocoding", {})
            dados.setdefault("overpass", {})

            return dados

        except (json.JSONDecodeError, OSError):
            return self._estrutura_vazia()

    def _salvar(self) -> None:
        self.caminho_cache.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(self.caminho_cache.parent),
            delete=False,
            suffix=".tmp",
        ) as temporario:
            json.dump(
                self._dados,
                temporario,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            caminho_temporario = temporario.name

        os.replace(caminho_temporario, self.caminho_cache)

    def _estrutura_vazia(self) -> Dict[str, Any]:
        return {
            "versao": 1,
            "geocoding": {},
            "overpass": {},
        }

    def _payload_geocoding(
        self,
        cidade: str,
        uf: str = "",
        pais: str = "Brasil",
    ) -> Dict[str, str]:
        return {
            "cidade": self._normalizar_texto(cidade),
            "uf": self._normalizar_texto(uf),
            "pais": self._normalizar_texto(pais),
        }

    def _normalizar_payload(self, payload: Any) -> Any:
        if isinstance(payload, dict):
            return {
                self._normalizar_texto(str(chave)): self._normalizar_payload(valor)
                for chave, valor in sorted(payload.items(), key=lambda item: str(item[0]))
            }

        if isinstance(payload, list):
            return [self._normalizar_payload(item) for item in payload]

        if isinstance(payload, tuple):
            return [self._normalizar_payload(item) for item in payload]

        if isinstance(payload, str):
            return self._normalizar_texto(payload)

        return payload

    def _gerar_chave(self, payload: Dict[str, Any]) -> str:
        payload_serializado = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

        return hashlib.sha256(payload_serializado.encode("utf-8")).hexdigest()

    def _expirado(self, item: Dict[str, Any], ttl_dias: int) -> bool:
        criado_em = item.get("criado_em")

        if not criado_em:
            return True

        try:
            data_criacao = datetime.fromisoformat(criado_em)
        except ValueError:
            return True

        if data_criacao.tzinfo is None:
            data_criacao = data_criacao.replace(tzinfo=timezone.utc)

        limite = datetime.now(timezone.utc) - timedelta(days=ttl_dias)

        return data_criacao < limite

    def _agora_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _normalizar_texto(self, texto: str) -> str:
        texto = texto.strip().lower()

        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(
            caractere
            for caractere in texto
            if not unicodedata.combining(caractere)
        )

        texto = re.sub(r"\s+", " ", texto)

        return texto