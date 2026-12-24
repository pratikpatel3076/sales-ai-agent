import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, settings
from app.main import app

SESSION = {"sales_agent_id": "agent-1", "external_lead_id": "lead-1"}


@pytest.fixture
def production(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "AUTH_REQUIRED", True)
    monkeypatch.setattr(settings, "JWT_SECRET", "test-secret")
    monkeypatch.setattr(settings, "INTERNAL_API_KEY", "test-key")
    monkeypatch.setattr(settings, "ENCRYPTION_KEY", "a-private-key")


@pytest.mark.parametrize("prefix", ["/api/v1", "/api/ai/api/v1", "/api"])
def test_copilot_needs_a_login_when_auth_is_required(production, prefix):
    with TestClient(app) as client:
        assert client.post(f"{prefix}/copilot/sessions", json=SESSION).status_code == 401


def test_production_refuses_the_encryption_key_published_in_the_repo(production, monkeypatch):
    monkeypatch.setattr(settings, "ENCRYPTION_KEY", Settings.model_fields["ENCRYPTION_KEY"].default)
    with pytest.raises(RuntimeError, match="ENCRYPTION_KEY"):
        with TestClient(app):
            pass


def test_production_refuses_a_malformed_encryption_key():
    # Falling back to a random key makes everything saved unreadable after a restart
    backend = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = {**os.environ, "APP_ENV": "production", "ENCRYPTION_KEY": "not-a-fernet-key"}
    result = subprocess.run(
        [sys.executable, "-c", "import app.compliance.encryption"], cwd=backend, env=env, capture_output=True
    )
    assert result.returncode != 0
