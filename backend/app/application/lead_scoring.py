from dataclasses import dataclass, field
from typing import Any

from backend.app.domain.entities import LeadPriority


@dataclass
class LeadQualificationResult:
    score_final: float
    motivos: list[str] = field(default_factory=list)
    penalidades: list[str] = field(default_factory=list)


class LeadScoringService:
    """Deterministic scoring and priority classification for lead opportunities."""

    STRONG_KEYWORDS = [
        "INDUSTRIA",
        "INDÚSTRIA",
        "FABRICA",
        "FÁBRICA",
        "DISTRIBUIDORA",
        "LOGISTICA",
        "LOGÍSTICA",
        "TRANSPORTADORA",
        "ALIMENTOS",
        "BEBIDAS",
        "EMBALAGENS",
        "ARMAZENAGEM",
        "ATACADO",
    ]

    BASE_SCORE = 35.0
    EMAIL_SCORE = 18.0
    PHONE_SCORE = 12.0
    WEBSITE_SCORE = 10.0
    CNPJ_SCORE = 10.0
    CNAE_SCORE = 5.0
    SIZE_SCORE = 5.0
    ACTIVE_REGISTRATION_SCORE = 5.0

    def score_lead(self, lead: Any) -> LeadQualificationResult:
        score = self.BASE_SCORE
        motivos: list[str] = []
        penalidades: list[str] = []

        texto = f"{self._get_field(lead, 'segmento')} {self._get_field(lead, 'endereco')}".upper()

        for palavra in self.STRONG_KEYWORDS:
            if palavra in texto:
                score += 7.0
                motivos.append(f"Segmento estratégico: {palavra.title()}")

        if self._has_field(lead, "email"):
            score += self.EMAIL_SCORE
            motivos.append("E-mail encontrado")

        if self._has_field(lead, "telefone"):
            score += self.PHONE_SCORE
            motivos.append("Telefone encontrado")

        if self._has_field(lead, "site"):
            score += self.WEBSITE_SCORE
            motivos.append("Website encontrado")

        if self._has_field(lead, "cnpj"):
            score += self.CNPJ_SCORE
            motivos.append("CNPJ disponível")

        if self._has_field(lead, "cnae"):
            score += self.CNAE_SCORE
            motivos.append("CNAE disponível")

        if self._has_field(lead, "porte"):
            score += self.SIZE_SCORE
            motivos.append("Porte informado")

        situacao = self._get_field(lead, "situacao_cadastral")
        if situacao and str(situacao).strip().lower() == "ativa":
            score += self.ACTIVE_REGISTRATION_SCORE
            motivos.append("CNPJ ativo")

        final_score = min(100.0, score)
        if final_score < 40:
            penalidades.append("Score abaixo do mínimo recomendado")

        return LeadQualificationResult(
            score_final=final_score,
            motivos=motivos,
            penalidades=penalidades,
        )

    def classificar_prioridade(self, score: float) -> str:
        if score >= 80:
            return LeadPriority.HIGH.value
        if score >= 50:
            return LeadPriority.MEDIUM.value
        if score >= 30:
            return LeadPriority.LOW.value
        return LeadPriority.DISCARD.value

    def _has_field(self, lead: Any, name: str) -> bool:
        value = self._get_field(lead, name)
        return bool(str(value).strip())

    def _get_field(self, lead: Any, name: str) -> str:
        if lead is None:
            return ""

        if isinstance(lead, dict):
            return str(lead.get(name, "") or "")

        if hasattr(lead, name):
            value = getattr(lead, name, "")
            if name == "cnpj" and hasattr(value, "value"):
                return str(value.value or "")
            return str(value or "")

        if hasattr(lead, "company"):
            company = getattr(lead, "company")
            if company is not None and hasattr(company, name):
                value = getattr(company, name, "")
                if name == "cnpj" and hasattr(value, "value"):
                    return str(value.value or "")
                return str(value or "")

        if name == "email" and hasattr(lead, "primary_email"):
            return str(getattr(lead, "primary_email", "") or "")
        if name == "telefone" and hasattr(lead, "primary_phone"):
            return str(getattr(lead, "primary_phone", "") or "")
        if name == "site" and hasattr(lead, "website"):
            return str(getattr(lead, "website", "") or "")

        return ""
