import json

import pytest
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.server import api, store
from cosmosforge.server.queue import job_queue


@pytest.mark.parametrize("endpoint", ["/eval", "/rollout/local"])
def test_harness_persists_for_workers(tmp_path, monkeypatch, endpoint):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda *args: tmp_path)
    client = TestClient(api.app)
    rejected_models = ["DeepSeek-V4.1-Flash-1017", "claude-sonnet-4-6"]
    if endpoint == "/eval":
        rejected_models.extend(["", "deepseek-flash"])
    else:
        response = client.post(endpoint, data={"task_id": "task", "harness": "claude-code",
                                              "model": "deepseek-flash"})
        assert response.status_code == 202
        assert store.load_run_meta(response.json()["run_id"])["model"] == "deepseek-flash"
    for model in rejected_models:
        response = client.post(endpoint, data={"task_id": "task", "checks": "rubrics",
            "harness": "claude-code", "model": model})
        assert response.status_code == 422
    response = client.post(endpoint, data={"task_id": "task", "checks": "rubrics",
        "harness": "claude-code", "model": "kimi-k3.1-pro"})
    if endpoint == "/eval":
        assert response.status_code == 422
        return
    assert response.status_code == 202
    run_id = response.json()["run_id"]
    assert store.load_run_meta(run_id)["harness"] == "claude-code"
    with job_queue._connect() as db:
        settings = json.loads(db.execute("SELECT settings FROM jobs WHERE run_id=?",
                                        (run_id,)).fetchone()[0])
    assert settings["harness"] == "claude-code"
    assert settings["model"] == "kimi-k3.1-pro"


@pytest.mark.parametrize("endpoint", ["/eval", "/eval/k8s"])
def test_review_rejects_nonstandard_model_before_submission(monkeypatch, endpoint):
    monkeypatch.setattr(api, "_auth", lambda _: "alice")
    monkeypatch.setattr(job_queue, "submit", lambda *a, **k: pytest.fail("must not submit"))
    response = TestClient(api.app).post(endpoint, data={"task_id":"task", "model":"kimi-k3.1-pro"})
    assert response.status_code == 422
    assert "deepseek-flash" in response.text


@pytest.mark.parametrize('endpoint',['/rollout','/rollout/k8s'])
@pytest.mark.parametrize('harness,model',[('unknown','deepseek-flash'),('pi','unknown'),('claude-code','DeepSeek-V4.1-Flash-1017')])
def test_rollout_rejects_invalid_combinations(monkeypatch,endpoint,harness,model):
    monkeypatch.setattr(api,'_auth',lambda _:'alice')
    monkeypatch.setattr(job_queue,'submit',lambda *a,**k: pytest.fail('must not submit'))
    response=TestClient(api.app).post(endpoint,data={'task_id':'task','harness':harness,'model':model})
    assert response.status_code==422


@pytest.mark.parametrize('kind,harness,model',[('eval','codex','kimi-k3.1-pro')])
def test_worker_rejects_incompatible_queue_settings(kind,harness,model):
    from cosmosforge.server.execution.task_runner import _execute
    with pytest.raises(ValueError,match='requires harness'):
        _execute({'run_id':'run-test','task_id':'task','owner':'alice','kind':kind,
                  'settings':{'harness':harness,'model':model}})


@pytest.mark.parametrize('endpoint', ['/eval', '/rollout'])
def test_backend_conflict_precedes_model_and_task_validation(monkeypatch, endpoint):
    monkeypatch.setattr(api, '_auth', lambda _: 'alice')
    monkeypatch.setattr(job_queue, 'submit', lambda *a, **k: pytest.fail('must not submit'))
    response = TestClient(api.app).post(endpoint, data={
        'task_id': 'invalid/task/path', 'harness': 'unsupported',
        'model': 'unsupported', 'k8s': 'true', 'local': 'true',
    })
    assert response.status_code == 422
    assert response.json() == {'detail': 'local and k8s cannot be combined'}
    assert store.list_runs() == []
