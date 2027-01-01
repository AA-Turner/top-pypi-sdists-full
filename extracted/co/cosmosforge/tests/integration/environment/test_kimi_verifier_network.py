"""Exercise Kimi bridge access and isolated Harbor verifier startup on Docker."""
import asyncio
import os
import uuid

import pytest

from cosmosforge.core.environment.harbor_settings import rollout_settings
from cosmosforge.core.environment.metto_proxy import metto_proxy


@pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1',
                    reason='requires Docker and the cached Python image')
def test_kimi_bridge_and_isolated_verifier(tmp_path, monkeypatch):
    from harbor.environments.docker.docker import DockerEnvironment
    from harbor.models.task.task import Task
    from harbor.models.trial.paths import TrialPaths
    from harbor.models.task.config import NetworkPolicy, NetworkMode

    task_dir = tmp_path / 'task'
    task_dir.mkdir()
    (task_dir / 'task.toml').write_text('''schema_version = "1.4"
[environment]
docker_image = "docker.1ms.run/library/python:3.12-slim"
[verifier]
environment_mode = "separate"
[verifier.environment]
docker_image = "docker.1ms.run/library/python:3.12-slim"
network_mode = "no-network"
''')
    (task_dir / "instruction.md").write_text("Network regression fixture")
    (task_dir / "tests").mkdir()
    (task_dir / "tests/test.sh").write_text("exit 0\n")
    task = Task(task_dir)
    monkeypatch.setenv('METTO_KIMI_API_KEY', 'test-key')
    monkeypatch.setenv('COSMOSFORGE_KIMI_PROXY_HOST', '172.17.0.1')
    with metto_proxy() as url:
        settings = rollout_settings(tmp_path / 'settings', model='kimi-k3.1-pro', proxy_url=url)

        async def check():
            for role in ('agent', 'verifier'):
                work = tmp_path / role
                work.mkdir()
                environment = DockerEnvironment(
                    environment_dir=work, environment_name='kimi-network-test',
                    session_id='kimi-test-' + uuid.uuid4().hex[:10],
                    trial_paths=TrialPaths(tmp_path / ('trial-' + role)),
                    task_env_config=task.config.environment if role == 'agent' else task.config.verifier.environment,
                    network_policy=NetworkPolicy(network_mode=NetworkMode.PUBLIC if role == 'agent' else NetworkMode.NO_NETWORK),
                    extra_docker_compose=settings['overlays'])
                try:
                    await environment.start(force_build=False)
                    code = f'''import urllib.request, urllib.error, http.client
req = urllib.request.Request({url + '/responses'!r}, data=b'{{"model":"other"}}', headers={{"Authorization":"Bearer test-key", "Content-Type":"application/json"}})
try:
    urllib.request.urlopen(req, timeout=3)
    raise AssertionError("unexpected success")
except urllib.error.HTTPError as exc:
    assert {role!r} == 'agent' and exc.code == 422, exc
except (urllib.error.URLError, TimeoutError, http.client.RemoteDisconnected, ConnectionResetError):
    assert {role!r} == 'verifier'
print("verified")
'''
                    import shlex
                    result = await environment.exec('python -c ' + shlex.quote(code), timeout_sec=15)
                    assert result.return_code == 0, result
                    assert 'verified' in result.stdout
                finally:
                    await environment.stop(delete=True)
        asyncio.run(check())
