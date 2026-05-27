from fastapi.testclient import TestClient

from backend.api.app import app


client = TestClient(app)


def test_root_is_available():
    response = client.get("/")

    assert response.status_code == 200
    assert "Alvo Certo API" in response.json()["message"]


def test_leads_list_is_available():
    response = client.get("/leads/?limite=3")

    assert response.status_code == 200
    body = response.json()
    assert "total" in body
    assert "items" in body


def test_analytics_overview_is_available():
    response = client.get("/analytics/overview")

    assert response.status_code == 200
    assert "total_leads" in response.json()


def test_admin_health_is_available():
    response = client.get("/admin/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
