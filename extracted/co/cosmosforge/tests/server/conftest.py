import pytest


@pytest.fixture(autouse=True)
def isolated_model_channels(monkeypatch, tmp_path):
    from cosmosforge import config
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path / "server")
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "server/users")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "server/runs")
    monkeypatch.setenv("COSMOSFORGE_STORAGE_WORKER", "0")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-deepseek")
    monkeypatch.setenv("METTO_KIMI_API_KEY", "test-kimi")
    monkeypatch.setenv("BINGXING_KIMI_API_KEY", "test-kimi")
    monkeypatch.delenv("COSMOSFORGE_KIMI_BASE_URL", raising=False)
    monkeypatch.setenv("COSMOSFORGE_MODEL_CHANNELS", str(tmp_path / "channels.json"))
