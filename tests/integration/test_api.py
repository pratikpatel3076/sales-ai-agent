from ai.config.settings import Settings
from ai.main import create_app
from fastapi.testclient import TestClient


def test_health_endpoint(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/health")
        ready = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    # The standalone AI service has no database of its own, so it must not claim one
    assert response.json()["database"] == "not_checked"
    assert ready.json()["database"] == "not_checked"
