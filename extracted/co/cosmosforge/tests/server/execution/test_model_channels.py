import json
import os

import pytest
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.core.k8s import cluster
from cosmosforge.server import api
from cosmosforge.server.execution import routing
from cosmosforge.server.queue import limits


@pytest.fixture
def admission(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(api.store, "find_task_payload", lambda *args: tmp_path)
    queued, saved = [], []
    monkeypatch.setattr(api.job_queue, "submit_prepared", lambda *args: queued.append(args))
    monkeypatch.setattr(api.store, "save_run_meta", lambda *args: saved.append(args))
    monkeypatch.setattr(cluster, "settings", lambda: {"docker_fallback": True})
    return TestClient(api.app), queued, saved


def channels(data):
    from pathlib import Path
    Path(os.environ["COSMOSFORGE_MODEL_CHANNELS"]).write_text(json.dumps(data))


def model_request(endpoint):
    if endpoint.startswith("/rollout"):
        return {"harness": "claude-code", "model": "kimi-k3.1-pro"}, "METTO_KIMI_API_KEY"
    return {"harness": "codex", "model": "deepseek-flash"}, "DEEPSEEK_API_KEY"


@pytest.mark.parametrize("endpoint", ["/eval/k8s", "/rollout/k8s", "/eval", "/rollout"])
def test_model_fallback_is_queued_in_docker_pool(admission, endpoint):
    client, queued, saved = admission
    params, _ = model_request(endpoint)
    channels({params["model"]: {"k8s": {"available": False, "reason": "egress proxy CONNECT 403"}}})
    response = client.post(endpoint, data={"task_id": "default/task", "checks": "rubrics",
                                          **params, "k8s": True})
    assert response.status_code == 202
    plan = response.json()
    assert plan['requested_backend'] == 'k8s' and plan['backend'] == 'docker'
    settings = queued[0][-1][0][1]
    assert settings['k8s'] is False and settings['backend'] == 'docker'
    assert 'CONNECT 403' in settings['fallback_reason']
    assert saved[0][1]['task_backends'] == plan['task_backends']


@pytest.mark.parametrize("failure", ["no_fallback", "docker_unavailable", "missing_key", "invalid_config"])
@pytest.mark.parametrize("endpoint", ["/eval/k8s", "/rollout/k8s"])
def test_rejected_submission_has_no_run_or_queue_entry(admission, monkeypatch, endpoint, failure):
    client, queued, saved = admission
    params, key = model_request(endpoint)
    model = params["model"]
    data = {model: {"k8s": {"available": False, "reason": "blocked"}}}
    if failure == 'no_fallback':
        monkeypatch.setattr(cluster, 'settings', lambda: {'docker_fallback': False})
    elif failure == 'docker_unavailable':
        data[model]['docker'] = {'available': False, 'reason': 'maintenance'}
    elif failure == 'missing_key':
        monkeypatch.delenv(key)
    else:
        data[model]['k8s']['available'] = 'false'
    channels(data)
    response = client.post(endpoint, data={'task_id': 'task', 'checks': 'rubrics',
                                          **params})
    assert response.status_code == 503
    assert not queued and not saved


def test_static_review_ignores_model_availability(admission, monkeypatch):
    client, queued, _ = admission
    monkeypatch.delenv('DEEPSEEK_API_KEY')
    monkeypatch.setattr(cluster, 'settings', lambda: {})
    monkeypatch.setattr(api, '_require_k8s', lambda **kw: None)
    channels({'deepseek-flash': {'k8s': {'available': False}}})
    response = client.post('/eval/k8s', data={'task_id': 'task', 'checks': 'oracle-nop'})
    assert response.status_code == 202 and response.json()['backend'] == 'k8s'
    assert queued[0][-1][0][1]['k8s'] is True


def test_other_models_and_restored_channel_remain_k8s(monkeypatch):
    monkeypatch.setattr(cluster, 'settings', lambda: {})
    channels({'deepseek-flash': {'k8s': {'available': False}}})
    assert routing.backend_plan('a', ['task'], True, model='kimi-k3.1-pro')['backend'] == 'k8s'
    channels({'deepseek-flash': {'k8s': {'available': True}}})
    assert routing.backend_plan('a', ['task'], True, model='deepseek-flash')['backend'] == 'k8s'


@pytest.mark.parametrize('endpoint', ['/eval', '/rollout'])
def test_direct_docker_submission_checks_credentials_and_channel(admission, endpoint):
    client, queued, saved = admission
    params, _ = model_request(endpoint)
    channels({params["model"]: {'docker': {'available': False, 'reason': 'unavailable'}}})
    response = client.post(endpoint, data={'task_id': 'task', 'checks': 'rubrics',
                                          **params})
    assert response.status_code == 503 and not queued and not saved


def test_kimi_checks_selected_provider_credential(admission, monkeypatch):
    client, queued, saved = admission
    monkeypatch.setenv('COSMOSFORGE_KIMI_BASE_URL', 'https://provider.example')
    monkeypatch.delenv('BINGXING_KIMI_API_KEY')
    response = client.post('/rollout', data={'task_id': 'task', 'model': 'kimi-k3.1-pro'})
    assert response.status_code == 503
    assert 'BINGXING_KIMI_API_KEY' in response.json()['detail']
    assert not queued and not saved


def test_fallback_revalidates_docker_concurrency(admission, monkeypatch):
    client, queued, saved = admission
    params, _ = model_request('/rollout/k8s')
    channels({params["model"]: {'k8s': {'available': False}}})
    monkeypatch.setattr(limits, 'user_budget', lambda policy, owner, k8s: 10 if k8s else 1)
    response = client.post('/rollout/k8s', data={'task_id': 'task', **params, 'concurrency': 2})
    assert response.status_code == 422 and not queued and not saved
    assert "Docker fallback limit" in response.json()["detail"]


def test_hot_flash_routing_at_admission(admission, tmp_path, monkeypatch):
    from cosmosforge.core.providers import deepseek as ds, deepseek_config

    client, queued, _ = admission
    monkeypatch.setenv("COSMOSFORGE_PIN_FLASH_1214", "1")
    monkeypatch.setenv("COSMOSFORGE_DEEPSEEK_CONFIG", str(tmp_path / "provider.json"))
    monkeypatch.setenv(ds.BACKUP_KEY, "alternate-test-secret")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "https://bingxing.example/v1")
    for name, expected in [("deepseek", ds.PRIMARY), ("bingxing", ds.ROLLOUT)]:
        deepseek_config.save({"review": name, "rollout": name})
        for endpoint, args in [
            ("/rollout", {}), ("/rollout", {"model": ds.PRIMARY}),
            ("/rollout", {"harness": "pi", "model": ds.ROLLOUT}),
            ("/eval", {"checks": "rubrics", "model": ds.ROLLOUT}),
        ]:
            result = client.post(endpoint, data={"task_id": "task", "k8s": False, **args})
            assert result.status_code == 202, result.text
            assert queued[-1][-1][0][1]["model"] == expected
    deepseek_config.config_path().write_text('{"review":"invalid"}')
    assert client.post("/rollout", data={"task_id": "task", "k8s": False}).status_code == 503
    assert client.post("/eval", data={"task_id": "task", "checks": "oracle-nop", "k8s": False}).status_code == 202
