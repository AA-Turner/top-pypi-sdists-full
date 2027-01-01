import json
import tomllib
from types import SimpleNamespace

import pytest
import yaml

from cosmosforge.core.environment.harbor_settings import review_settings, rollout_settings
from cosmosforge.server.execution import task_runner


@pytest.mark.parametrize("provider,key,model", [
    ("metto", "METTO_KIMI_API_KEY", "kimi-k3.1-pro"),
    ("bingxing", "BINGXING_KIMI_API_KEY", "Kimi-K3.1-Pro"),
])
def test_explicit_kimi_provider(tmp_path, monkeypatch, provider, key, model):
    from cosmosforge.core.environment.metto_proxy import kimi_settings
    path = tmp_path / "provider.json"
    monkeypatch.setenv("COSMOSFORGE_KIMI_CONFIG", str(path))
    monkeypatch.setenv("COSMOSFORGE_KIMI_BASE_URL", "https://old.example")
    monkeypatch.setenv(key, "selected-key")
    path.write_text(json.dumps({"provider": provider, "bingxing_base_url": "https://new.example/v1/"}))
    expected = "https://metto-api.com/v1" if provider == "metto" else "https://new.example/v1"
    assert kimi_settings() == (key, expected, model)
    result = rollout_settings(tmp_path / "job", model="kimi-k3.1-pro", proxy_url="http://localhost/v1")
    config = tomllib.loads(open(result["kwargs"]["config"]).read())
    assert config["model_providers"]["metto_kimi"]["env_key"] == key
    monkeypatch.delenv(key)
    with pytest.raises(ValueError, match=key):
        kimi_settings()


def test_kimi_provider_reload_and_invalid_config(tmp_path, monkeypatch):
    from cosmosforge.core.environment.metto_proxy import kimi_settings
    path = tmp_path / "provider.json"
    monkeypatch.setenv("COSMOSFORGE_KIMI_CONFIG", str(path))
    monkeypatch.setenv("METTO_KIMI_API_KEY", "metto")
    monkeypatch.setenv("BINGXING_KIMI_API_KEY", "bingxing")
    for provider, expected in [("metto", "METTO_KIMI_API_KEY"), ("bingxing", "BINGXING_KIMI_API_KEY")]:
        path.write_text(json.dumps({"provider": provider, "bingxing_base_url": "https://native.example"}))
        assert kimi_settings()[0] == expected
    for data in [{"provider": "typo"}, [], {"provider": "metto", "api_key": "secret"}]:
        path.write_text(json.dumps(data))
        with pytest.raises(ValueError):
            kimi_settings()
    path.unlink()
    with pytest.raises(FileNotFoundError):
        kimi_settings()


@pytest.mark.parametrize("provider,key", [("metto", "METTO_KIMI_API_KEY"),
                                         ("bingxing", "BINGXING_KIMI_API_KEY")])
def test_k8s_bridge_receives_selected_provider(tmp_path, monkeypatch, provider, key):
    import asyncio
    from cosmosforge.core.k8s.model import start_bridge

    path = tmp_path / "provider.json"
    path.write_text(json.dumps({"provider": provider, "bingxing_base_url": "https://native.example"}))
    monkeypatch.setenv("COSMOSFORGE_KIMI_CONFIG", str(path))
    monkeypatch.setenv(key, "selected-secret")
    calls = []

    async def call(args, **kwargs):
        calls.append((args, kwargs))
        return 0, "", ""

    asyncio.run(start_bridge(call, "test-pod", {"model": "kimi-k3.1-pro", "harness": "claude-code"}))
    settings = json.loads(calls[0][1]["data"])["settings"]
    assert settings["key"] == "selected-secret"
    assert settings["upstream_base"] == ("https://metto-api.com/v1" if provider == "metto"
                                         else "https://native.example/v1")
    assert settings["upstream_model"] == ("kimi-k3.1-pro" if provider == "metto" else "Kimi-K3.1-Pro")
    compile(json.loads(calls[0][1]["data"])["script"], "model-bridge", "exec")


def test_kimi_review_and_rollout_use_responses_bridge(tmp_path):
    url = "http://172.17.0.1:43001/v1"
    review = review_settings(tmp_path / "review", model="kimi-k3.1-pro", proxy_url=url)
    rollout = rollout_settings(tmp_path / "rollout", model="kimi-k3.1-pro", proxy_url=url)
    assert review["agent"] == rollout["harness"] == "codex"
    assert review["model"] == rollout["model"] == "kimi-k3.1-pro"
    for path in (review["agent_kwargs"]["config"], rollout["kwargs"]["config"]):
        with open(path, "rb") as file:
            config = tomllib.load(file)
        assert config["model_provider"] == "metto_kimi"
        assert config["model_providers"]["metto_kimi"] == {
            "name": "Metto Kimi", "base_url": url,
            "env_key": "METTO_KIMI_API_KEY", "wire_api": "responses",
            "requires_openai_auth": False, "supports_websockets": False}
    for path in review["environment_kwargs"]["extra_docker_compose"] + rollout["overlays"]:
        overlay = yaml.safe_load(open(path))
        assert "extra_hosts" not in overlay.get("services", {}).get("main", {})


def test_deepseek_remains_default(tmp_path):
    assert review_settings(tmp_path / "review")["model"] == "deepseek-flash"
    assert rollout_settings(tmp_path / "rollout")["model"] == "deepseek-flash"


def test_isolated_review_worker_passes_selected_model(monkeypatch):
    observed = {}

    def evaluate_task(*args, **kwargs):
        observed.update(kwargs)
        return SimpleNamespace(to_json=lambda: '{"passed": true}')

    monkeypatch.setattr(task_runner.store, "find_task_payload", lambda *_: None)
    monkeypatch.setattr(task_runner, "evaluate_task", evaluate_task)
    result = task_runner._execute({"run_id": "run", "task_id": "task", "owner": "alice",
                                  "attempt_id": "attempt", "kind": "eval",
                                  "settings": {"checks": ["rubrics"],
                                               "model": "deepseek-flash", "harness": "codex"}})
    assert result == {"passed": True}
    assert observed["model"] == "deepseek-flash"
    assert observed["harness"] == "codex"


def test_claude_kimi_uses_proxy_and_secret_reference(tmp_path, monkeypatch):
    monkeypatch.setenv("METTO_KIMI_API_KEY", "secret-test-key")
    url = "http://172.17.0.1:43001"
    review = review_settings(tmp_path / "review", model="kimi-k3.1-pro",
                             harness="claude-code", proxy_url=url)
    rollout = rollout_settings(tmp_path / "rollout", model="kimi-k3.1-pro",
                               harness="claude-code", proxy_url=url)
    assert review["agent"] == rollout["harness"] == "claude-code"
    assert review["agent_kwargs"] == rollout["kwargs"] == {"reasoning_effort": "max"}
    assert review["agent_env"] == rollout["env"]
    assert rollout["env"]["ANTHROPIC_BASE_URL"] == url
    assert rollout["env"]["ANTHROPIC_API_KEY"] == "${METTO_KIMI_API_KEY}"
    assert "secret-test-key" not in str(review) + str(rollout)
    from harbor.agents.installed.claude_code import ClaudeCode
    from harbor.utils.env import resolve_env_vars
    agent = ClaudeCode(logs_dir=tmp_path / "agent", model_name="kimi-k3.1-pro",
                       extra_env=resolve_env_vars(rollout["env"]), **rollout["kwargs"])
    env = agent._resolve_auth_env()
    assert agent.options.reasoning_effort == "max"
    assert env["ANTHROPIC_BASE_URL"] == url
    assert env["ANTHROPIC_API_KEY"] == "secret-test-key"
    assert agent._resolved_model_name() == "kimi-k3.1-pro"


def test_claude_requires_kimi_and_credentials(tmp_path, monkeypatch):
    import pytest
    for model in (None, "deepseek-flash", "claude-sonnet-4-6"):
        with pytest.raises(ValueError):
            rollout_settings(tmp_path, harness="claude-code", model=model)
    monkeypatch.delenv("METTO_KIMI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="METTO_KIMI_API_KEY"):
        rollout_settings(tmp_path, harness="claude-code", model="kimi-k3.1-pro")
    monkeypatch.setenv("METTO_KIMI_API_KEY", "test-key")
    with pytest.raises(ValueError, match="Messages proxy"):
        rollout_settings(tmp_path, harness="claude-code", model="kimi-k3.1-pro")


def test_claude_native_binary_overlay(tmp_path, monkeypatch):
    binary = tmp_path / "claude"
    binary.write_bytes(b"\x7fELF")
    binary.chmod(0o755)
    monkeypatch.setenv("METTO_KIMI_API_KEY", "test-key")
    monkeypatch.setenv("COSMOSFORGE_CLAUDE_BINARY", str(binary))
    settings = rollout_settings(tmp_path / "jobs", harness="claude-code",
                                model="kimi-k3.1-pro", proxy_url="http://172.17.0.1:43001")
    overlay = yaml.safe_load(open(settings["overlays"][-1]))
    assert overlay["services"]["main"]["volumes"][0] == {
        "type": "bind", "source": str(binary), "target": "/usr/local/bin/claude",
        "read_only": True}


@pytest.mark.parametrize("responses, expected_status, requests", [
    (["paused", "ok"], 200, 2),
    (["paused", "paused", "paused", "ok"], 400, 3),
    (["invalid", "ok"], 400, 1),
])
def test_bingxing_messages_retries_paused_fallback(monkeypatch, responses, expected_status, requests):
    import asyncio
    from unittest.mock import AsyncMock

    import httpx

    from cosmosforge.core.environment import metto_proxy

    bodies = {
        "paused": {"error": {"message": (
            "litellm.BadRequestError: Invalid request parameters. "
            "Error doing the fallback: litellm.ServiceUnavailableError: "
            "Model 'anthropic/ep-kimik31pro' is currently paused and cannot accept requests."
        )}},
        "invalid": {"error": {"message": "Invalid request parameters."}},
        "ok": {"id": "msg_test"},
    }
    seen = []

    def upstream(request):
        outcome = responses[len(seen)]
        seen.append(json.loads(request.content))
        return httpx.Response(200 if outcome == "ok" else 400, json=bodies[outcome])

    async def request_bridge():
        client = httpx.AsyncClient
        monkeypatch.setattr(metto_proxy.httpx, "AsyncClient", lambda **kwargs: client(
            transport=httpx.MockTransport(upstream), **kwargs))
        app = metto_proxy._claude_app("test", upstream_model="Kimi-K3.1-Pro")
        async with client(transport=httpx.ASGITransport(app=app), base_url="http://bridge") as proxy:
            return await proxy.post("/v1/messages", headers={"x-api-key": "test"},
                                    json={"model": "kimi-k3.1-pro", "messages": []})

    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    response = asyncio.run(request_bridge())
    assert response.status_code == expected_status
    assert response.json() == bodies[responses[requests - 1]]
    assert seen == [{"model": "Kimi-K3.1-Pro", "messages": []}] * requests


def test_bridge_readiness_timeout_retries_probe_only(monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock
    from cosmosforge.core.k8s import model
    monkeypatch.setattr(model.metto_proxy, 'kimi_settings', lambda: ('TEST_BRIDGE_KEY', 'https://example.test', 'kimi-k3.1-pro'))
    monkeypatch.setenv('TEST_BRIDGE_KEY', 'test')
    calls = []
    async def call(args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 2:
            raise TimeoutError()
        return 0, b'', b''
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    asyncio.run(model.start_bridge(call, 'test', {'model': 'kimi-k3.1-pro', 'harness': 'claude-code'}))
    assert len(calls) == 3
    assert all(c['replay_short_request'] for c in calls[1:])
    assert sum('data' in c for c in calls) == 1


def test_bridge_install_partial_input_and_replay_after_consumption(tmp_path):
    import subprocess
    import sys
    from cosmosforge.core.k8s.model import _INSTALL
    script = _INSTALL.replace("Path('/tmp')", f"Path({str(tmp_path)!r})")
    payload = json.dumps({'script': 'print(42)', 'settings': {'key': 'test-secret'}})
    def run(data):
        return subprocess.run([sys.executable, '-c', script], input=data, text=True,
                              capture_output=True, timeout=5)
    assert run(payload[:20]).returncode != 0
    assert not (tmp_path / 'cf-ready').exists()
    assert not (tmp_path / 'cf-model.json').exists()
    assert run(payload).returncode == 0
    assert (tmp_path / 'cf-ready').exists()
    assert (tmp_path / 'cf-model.json').stat().st_mode & 0o777 == 0o600
    (tmp_path / 'cf-model.json').unlink()  # The bridge has consumed the key.
    assert run(payload).returncode == 0
    assert not (tmp_path / 'cf-model.json').exists()
    assert (tmp_path / 'cf-model.py').read_text() == 'print(42)'


@pytest.mark.parametrize('failure', [TimeoutError, RuntimeError])
def test_bridge_setup_retries_only_transient_errors(monkeypatch, failure):
    import asyncio
    from unittest.mock import AsyncMock
    from cosmosforge.core.k8s import model
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'test-secret')
    calls = []
    async def call(args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise failure('upload failure')
        return 0, b'', b''
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    operation = model.start_bridge(call, 'test', {'model': 'deepseek-flash', 'harness': 'codex'})
    if failure is RuntimeError:
        with pytest.raises(RuntimeError, match='upload failure'):
            asyncio.run(operation)
        assert len(calls) == 1
    else:
        asyncio.run(operation)
        assert calls[0]['data'] == calls[1]['data']
        assert calls[0]['replay_short_request']
        assert len(calls) == 3


def test_bridge_setup_outage_is_bounded(monkeypatch):
    import asyncio
    from cosmosforge.core.k8s import model
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'test-secret')
    original = asyncio.wait_for
    async def bounded(operation, timeout):
        assert timeout == 600
        return await original(operation, timeout=.01)
    async def call(*args, **kwargs):
        raise TimeoutError('disconnected')
    monkeypatch.setattr(asyncio, 'wait_for', bounded)
    with pytest.raises(TimeoutError):
        asyncio.run(model.start_bridge(call, 'test', {'model': 'deepseek-flash', 'harness': 'codex'}))


@pytest.mark.parametrize('model', ['deepseek-flash', 'kimi-k3.1-pro'])
@pytest.mark.parametrize('k8s', [False, True])
def test_pi_native_harbor_connection(tmp_path, monkeypatch, model, k8s):
    from harbor.agents.factory import AgentFactory
    from harbor.models.trial.config import AgentConfig
    from cosmosforge.core.k8s.model import model_settings, CLIENT_KEY, BRIDGE_URL
    monkeypatch.setenv('LITELLM_LOCAL_MODEL_COST_MAP', 'True')
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'deepseek-test')
    monkeypatch.setenv('METTO_KIMI_API_KEY', 'kimi-test')
    proxy = 'http://172.17.0.1:43001/v1'
    if k8s:
        settings, _ = model_settings({'model_bridge': {'image': 'bridge'}}, tmp_path,
                                     'pi', model)
    else:
        settings = rollout_settings(tmp_path, harness='pi', model=model, proxy_url=proxy)
    agent = AgentFactory.create_agent_from_config(AgentConfig(
        name='pi', model_name=model, kwargs=settings['kwargs'], env=settings['env']),
        logs_dir=tmp_path / 'logs')
    custom = agent._build_custom_models_json(agent.model_connection, model)
    provider = custom['providers']['harbor-endpoint']
    assert provider['api'] == 'openai-responses'
    assert provider['apiKey'] == '$OPENAI_API_KEY'
    assert provider['models'] == [{'id': model}]
    assert provider['baseUrl'] == (BRIDGE_URL + '/v1' if k8s else
                                  proxy if model == 'kimi-k3.1-pro' else 'https://api.deepseek.com')
    assert agent.model_connection.api_key == (CLIENT_KEY if k8s else
                                            'kimi-test' if model == 'kimi-k3.1-pro' else 'deepseek-test')
    assert 'deepseek-test' not in str(settings) and 'kimi-test' not in str(settings)


@pytest.mark.parametrize('harness', ['pi', 'codex'])
def test_rollout_worker_accepts_selected_harness(tmp_path, monkeypatch, harness):
    observed = {}
    monkeypatch.setattr(task_runner.store, 'find_task_payload', lambda *_: tmp_path)
    monkeypatch.setattr(task_runner.store, 'harbor_dir', lambda *_: tmp_path / 'jobs')
    def run(*args, **kwargs):
        observed.update(kwargs)
        return {'passed': True}
    monkeypatch.setattr(task_runner, 'run_rollout', run)
    result = task_runner._execute({'run_id': 'run', 'task_id': 'task', 'owner': 'alice',
        'attempt_id': 'attempt', 'kind': 'rollout', 'settings': {'harness': harness, 'n': 1}})
    assert result == {'passed': True}
    assert observed['harness'] == harness and observed['model'] == 'deepseek-flash'


def test_pi_runtime_skips_network_install(tmp_path, monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock
    from harbor.agents.installed.pi import Pi
    from cosmosforge.core.agents.pi import RuntimePi
    monkeypatch.setenv('LITELLM_LOCAL_MODEL_COST_MAP', 'True')
    install = AsyncMock()
    monkeypatch.setattr(Pi, 'install', install)
    agent = RuntimePi(logs_dir=tmp_path, model_name='deepseek-flash', version='0.85.1')
    environment = SimpleNamespace(exec=AsyncMock(return_value=SimpleNamespace(
        return_code=0, stdout='0.85.1', stderr='')))
    asyncio.run(agent.install(environment))
    install.assert_not_awaited()
    assert 'export PATH=/opt/cosmosforge-pi/bin:$PATH' in environment.exec.call_args.kwargs['command']
    environment.exec.return_value.return_code = 1
    asyncio.run(agent.install(environment))
    install.assert_awaited_once_with(environment)


def test_pi_runtime_overlay_and_invalid_path(tmp_path, monkeypatch):
    from cosmosforge.core.agents.pi_settings import overlays
    runtime = tmp_path / 'runtime'
    monkeypatch.setenv('COSMOSFORGE_PI_RUNTIME', str(runtime))
    with pytest.raises(ValueError, match='Pi runtime requires'):
        overlays(tmp_path / 'job')
    (runtime / 'bin').mkdir(parents=True)
    for name in ('node', 'pi'):
        path = runtime / 'bin' / name
        path.write_text('executable')
        path.chmod(0o755)
    result = overlays(tmp_path / 'job')
    volume = yaml.safe_load(open(result[-1]))['services']['main']['volumes'][0]
    assert volume == {'type': 'bind', 'source': str(runtime),
                      'target': '/opt/cosmosforge-pi', 'read_only': True}


@pytest.mark.parametrize("name, label", [("claude", "Claude Code"), ("codex", "Codex")])
def test_missing_configured_binary_keeps_original_message(tmp_path, monkeypatch, name, label):
    from cosmosforge.core.environment.harbor_settings import _claude_overlays, docker_overlays

    missing = tmp_path / "missing"
    monkeypatch.setenv(f"COSMOSFORGE_{name.upper()}_BINARY", str(missing))
    overlays = _claude_overlays if name == "claude" else docker_overlays
    with pytest.raises(FileNotFoundError) as error:
        overlays(tmp_path)
    assert str(error.value) == f"{label} binary not found or executable: {missing}"
