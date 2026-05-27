from types import SimpleNamespace

from backend.app.application.lead_scoring import LeadScoringService


def test_lead_scoring_includes_contact_and_cnpj_improves_score():
    lead = SimpleNamespace(
        segmento="Indústrias",
        endereco="Rua das Flores",
        telefone="+55 31 99999-9999",
        email="vendas@example.com",
        site="https://example.com",
        cnpj="12.345.678/0001-95",
        cnae="1234567",
        porte="Grande",
        situacao_cadastral="ATIVA",
    )

    service = LeadScoringService()
    resultado = service.score_lead(lead)

    assert resultado.score_final >= 80
    assert "E-mail encontrado" in resultado.motivos
    assert "Telefone encontrado" in resultado.motivos
    assert "Website encontrado" in resultado.motivos
    assert "CNPJ disponível" in resultado.motivos
    assert "CNPJ ativo" in resultado.motivos


def test_classificar_prioridade_returns_expected_labels():
    service = LeadScoringService()

    assert service.classificar_prioridade(85) == "Alta"
    assert service.classificar_prioridade(65) == "Media"
    assert service.classificar_prioridade(35) == "Baixa"
    assert service.classificar_prioridade(20) == "Descartar"
