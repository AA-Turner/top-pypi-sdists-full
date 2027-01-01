import httpx
import pytest

from cosmosforge.core.environment.metto_proxy import metto_proxy


def test_metto_proxy_requires_server_key(monkeypatch):
    monkeypatch.delenv("METTO_KIMI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="METTO_KIMI_API_KEY"):
        with metto_proxy():
            pass


def test_metto_proxy_auth_and_model_validation(monkeypatch):
    monkeypatch.setenv("METTO_KIMI_API_KEY", "test-key")
    monkeypatch.setenv("COSMOSFORGE_KIMI_PROXY_HOST", "127.0.0.1")
    with metto_proxy() as url:
        assert url.startswith("http://127.0.0.1:")
        target = url + "/responses"
        with httpx.Client(trust_env=False) as client:
            assert client.post(target, json={"model": "kimi-k3.1-pro"}).status_code == 401
            response = client.post(target, headers={"Authorization": "Bearer test-key"},
                                   json={"model": "other"})
            assert response.status_code == 422
