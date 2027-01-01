import pytest

from cosmosforge.core.providers import health


@pytest.mark.parametrize("detail,expected", [
    ("UnknownApiError: API Error: 402 Insufficient Balance", "balance"),
    ('{"api_error_status":402}', "balance"),
    ("Request rejected (429) · concurrency_limit_exceeded", "limit"),
    ("HTTP/1.1 503", "transport"), ("API Error: 403", "auth"),
    ("docker build failed HTTP 429", None), ("AgentTimeoutError: 402s", None),
    ("Wrong answer: expected 429", None), ("context length exceeded", None),
])
def test_classification(detail, expected):
    assert health.classify(detail) == expected


def test_backoff_single_outage_and_ramp():
    p = dict(limit=64, target=64, effective=64)
    health.failure(p, "limit", 0)
    health.failure(p, "limit", 5)
    assert p["until"] == 30 and p["target"] == 48
    health.failure(p, "limit", 30, probe=True)
    assert p["until"] == 90 and p["target"] == 36
    health.recovered(p, 90)
    assert p["effective"] == 8
    for i, cap in enumerate([16, 32, 36, 36, 40], 1):
        health.ramp(p, 90 + i*60)
        assert p["effective"] == cap


def test_transport_burst_and_balance():
    p = {"state": "healthy"}
    for i in [1, 2, 100, 101]:
        health.failure(p, "transport", i)
        assert p["state"] == "healthy"
    health.failure(p, "transport", 102)
    assert p["until"] == 162
    for i, delay in enumerate([900, 1800, 3600, 3600]):
        health.failure(p, "balance", i, probe=True)
        assert p["until"] == i + delay


@pytest.mark.parametrize("reward", [0.0, 1.0])
def test_balance_failure_never_scores(tmp_path, monkeypatch, reward):
    from types import SimpleNamespace
    from cosmosforge.core import rollout
    from cosmosforge.core.providers import deepseek as ds
    from cosmosforge.core.rollouts import retry
    from cosmosforge.server.queue.admission import providers

    events = []
    monkeypatch.setattr(providers, "observe", lambda *args: events.append(args))
    trial = {"index": 1, "reward": reward, "error": None, "agent_error": "UnknownApiError",
             "agent_error_detail": "API Error: 402 Insufficient Balance"}
    monkeypatch.setattr(rollout, "rollout_result", lambda *args: {"trials": [trial], "error": None})
    result = retry.recover("task", tmp_path, 1, {}, {"job_name": "job"}, SimpleNamespace(returncode=0),
                           60, route=ds.Route(ds.PRIMARY, attempt="live"),
                           reserve_retry=lambda *a, **kw: pytest.fail("spent ordinary retry"))
    assert events[0][:2] == (ds.PRIMARY, "balance")
    assert result["error"] and result["mean_at_n"] is None
    assert trial["reward"] is None and trial["verifier_reward"] == reward


def test_probe_balance_and_model(monkeypatch):
    from cosmosforge.server.queue.admission import probes

    monkeypatch.setenv(probes.ds.OFFICIAL_KEY, "test")
    monkeypatch.setenv(probes.ds.BACKUP_KEY, "test")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "https://example.test/v1")
    for ready in [False, True]:
        monkeypatch.setattr(probes.httpx, "get", lambda *a, **kw:
                            probes.httpx.Response(200, json={"is_available": ready}))
        assert probes.check("deepseek", "balance") == (None if ready else "balance")
    monkeypatch.setattr(probes.httpx, "post", lambda *a, **kw: probes.httpx.Response(429))
    assert probes.check("bingxing", "limit") == "limit"


def test_retry_after_and_credentials():
    p = {"state": "healthy"}
    health.failure(p, "limit", 5, "Retry-After: 70")
    assert p["until"] == 75
    health.failure(p, "auth", 76, probe=True)
    assert p["state"] == "disabled" and p["until"] is None
    assert health.classify("KubernetesTransportError: HTTP 503") is None
