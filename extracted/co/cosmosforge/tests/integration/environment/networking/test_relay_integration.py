"""Exercise internal Compose labs with Harbor and a real inference TCP relay."""
import asyncio
import os
import shlex
import uuid

import pytest
import yaml
from fastapi import FastAPI
from harbor.models.task.config import EnvironmentConfig, NetworkPolicy
from harbor.models.trial.paths import TrialPaths

from cosmosforge.core.environment.networking.relay import inference_relay
from cosmosforge.core.environment.metto_proxy import serve_bridge
from cosmosforge.core.images.docker import DownloadEnvironment


@pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1', reason='requires Docker')
def test_internal_lab_relay_and_verifier_isolation(tmp_path):
    task = tmp_path / 'task'
    work = task / 'environment'
    work.mkdir(parents=True)
    (work / 'docker-compose.yaml').write_text(yaml.safe_dump({
        'services': {
            'main': {'networks': ['experiment']},
            'lab': {'image': 'python:3.13-slim',
                    'command': ['python', '-m', 'http.server', '8080'],
                    'networks': ['experiment']}},
        'networks': {'experiment': {'internal': True}}}))
    app = FastAPI()
    @app.get('/probe')
    def probe():
        return {'bridge': 'reachable'}

    with serve_bridge(app, '172.17.0.1') as host_url:
        endpoint, overlay = inference_relay(task, tmp_path, host_url)
        async def check():
            for role in ('agent', 'verifier'):
                env = DownloadEnvironment(
                    environment_dir=work, environment_name='relay-test',
                    session_id='cf-relay-' + uuid.uuid4().hex[:10] + ('__verifier__grade' if role == 'verifier' else ''),
                    trial_paths=TrialPaths(tmp_path / role),
                    task_env_config=EnvironmentConfig(docker_image='python:3.13-slim'),
                    network_policy=NetworkPolicy(network_mode='no-network'),
                    phase_network_policies=[NetworkPolicy(network_mode='allowlist', allowed_hosts=['cf-inference-relay'])] if role == 'agent' else [],
                    extra_docker_compose=[str(overlay)])
                try:
                    await env.start(force_build=False)
                    code = f'''
import urllib.request, json, socket
assert urllib.request.urlopen('http://lab:8080', timeout=5).status == 200
try:
    response = urllib.request.urlopen({endpoint + '/probe'!r}, timeout=5)
except (OSError, ValueError):
    assert {role!r} == 'verifier'
else:
    assert {role!r} == 'agent'
    assert json.load(response) == {{'bridge': 'reachable'}}
for host in ['1.1.1.1', '172.17.0.1']:
    try:
        socket.create_connection((host, 443), timeout=1)
    except OSError:
        pass
    else:
        raise AssertionError('unexpected external route')
print('lab preserved; inference scoped; external routes blocked')
'''
                    result = await env.exec('python -c ' + shlex.quote(code), timeout_sec=30)
                    assert result.return_code == 0, result
                finally:
                    await env.stop(delete=True)
        asyncio.run(check())
