import pytest
from app.db import database
from app.db.base import Base
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine


@pytest.fixture()
def use_database(monkeypatch):
    """Point the app at another SQLite file for one test."""
    engines = []

    def switch(path):
        engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
        engines.append(engine)
        monkeypatch.setattr(database, "engine", engine)
        return engine

    yield switch
    for engine in engines:
        engine.dispose()


def test_health_reports_a_working_database(use_database, tmp_path):
    Base.metadata.create_all(bind=use_database(tmp_path / "app.db"))

    with TestClient(app) as client:
        response = client.get("/health")
        ready = client.get("/ready")
        core = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] == "connected"
    assert ready.status_code == 200
    assert ready.json()["status"] == "healthy"
    assert ready.json()["database"] == "connected"
    assert core.json()["data"]["status"] == "healthy"


@pytest.mark.parametrize("path", ["missing-folder/app.db", "no-tables.db"])
def test_health_fails_when_the_database_is_unusable(use_database, tmp_path, path):
    use_database(tmp_path / path)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"
    assert response.json()["database"] == "unavailable"
    # /health needs no login, so it must not reveal where the database is
    assert str(tmp_path) not in response.text


def test_ready_fails_when_the_database_is_unusable(use_database, tmp_path):
    use_database(tmp_path / "missing-folder/app.db")

    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"
    assert response.json()["reason"] == "Database unavailable"
    assert str(tmp_path) not in response.text


def test_core_health_reports_an_unusable_database_without_failing(use_database, tmp_path):
    use_database(tmp_path / "missing-folder/app.db")

    with TestClient(app) as client:
        response = client.get("/api/health")

    # The UI reads auth_required from here, and skips the login page if the request fails
    assert response.status_code == 200
    assert "auth_required" in response.json()["data"]
    assert response.json()["data"]["status"] == "unavailable"
