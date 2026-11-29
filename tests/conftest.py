# Shared pytest fixtures; pytest auto-loads this file for every test in tests/.

import pytest

from app.config import Settings, get_settings


# Isolate every test from the shell/CI environment: clear Settings env vars and the cached settings.
@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
