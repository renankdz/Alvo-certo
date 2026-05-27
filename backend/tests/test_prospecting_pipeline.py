from types import SimpleNamespace

from backend.app.application.prospecting_pipeline import ProspectingPipeline
from backend.app.domain import ProspectingFilters


class DummyProvider:
    def __init__(self, leads):
        self.leads = leads

    def search(self, filters):
        return self.leads


def test_prospecting_pipeline_filters_by_minimum_score():
    high_quality_lead = SimpleNamespace(
        company=SimpleNamespace(
            legal_name="Empresa Boa",
            cnpj="12345678000195",
            phone_from_registry="(31) 99999-9999",
            address=SimpleNamespace(city="Contagem", state="MG"),
            source="OpenStreetMap",
            main_cnae="",
            size="Médio",
            registration_status=SimpleNamespace(value="ativa"),
        ),
        segment="Indústrias",
        status="Novo",
        contacts=[SimpleNamespace(type="email", value="contato@example.com")],
        geo_point=SimpleNamespace(latitude=0.0, longitude=0.0),
    )

    low_quality_lead = SimpleNamespace(
        company=SimpleNamespace(
            legal_name="Empresa Fraca",
            cnpj="",
            phone_from_registry="",
            address=SimpleNamespace(city="Contagem", state="MG"),
            source="OpenStreetMap",
            main_cnae="",
            size="",
            registration_status=SimpleNamespace(value=""),
        ),
        segment="",
        status="Novo",
        contacts=[],
        geo_point=SimpleNamespace(latitude=0.0, longitude=0.0),
    )

    provider = DummyProvider([high_quality_lead, low_quality_lead])
    pipeline = ProspectingPipeline(provider=provider)
    filters = ProspectingFilters(
        uf="MG",
        municipio="Contagem",
        termo="industria",
        limite=10,
        score_minimo=40,
    )

    leads = pipeline.execute(filters)

    assert len(leads) == 1
    assert leads[0].company.legal_name == "Empresa Boa"
    assert leads[0].score.value >= 40
