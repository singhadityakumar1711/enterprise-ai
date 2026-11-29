# Tests for /health and settings; run with `uv run pytest`.

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app


# Deterministic settings: skip .env (env vars are cleared by conftest.py), so defaults apply.
def fake_settings() -> Settings:
    return Settings(_env_file=None, postgres_password="test-pw")


# In-process test client with get_settings swapped for fake_settings, reset after each test.
@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = fake_settings
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "env": "dev", "version": "0.1.0"}


# The DB URL is built correctly and the password never leaks through repr().
def test_settings_build_database_url_and_hide_password():
    s = fake_settings()
    assert s.database_url == "postgresql+psycopg://assistant:test-pw@db:5432/assistant"
    assert "test-pw" not in repr(s)
