from typing import Any

from backend.app.application.lead_scoring import (
    LeadQualificationResult,
    LeadScoringService,
)


class ServicoQualificacaoLeads:
    def __init__(
        self,
        scoring_service: LeadScoringService | None = None,
    ) -> None:
        self.scoring_service = scoring_service or LeadScoringService()

    def qualificar_empresa(self, lead: Any) -> LeadQualificationResult:
        return self.scoring_service.score_lead(lead)

    def classificar_prioridade(self, score: float) -> str:
        return self.scoring_service.classificar_prioridade(score)
