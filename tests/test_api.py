from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "RiskIntel" in response.text


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_history_endpoint():
    response = client.get("/api/history")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_report_endpoint():
    response = client.get("/api/report")
    assert response.status_code in [200, 404]


def test_api_documentation():
    response = client.get("/openapi.json")
    assert response.status_code == 200