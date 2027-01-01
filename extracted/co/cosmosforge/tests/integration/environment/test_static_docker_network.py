"""Verify static isolation with the real Harbor Docker provider."""

import asyncio
import json
import os
import shlex
import subprocess
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from fastapi import FastAPI
from harbor.models.task.config import EnvironmentConfig, NetworkMode, NetworkPolicy
from harbor.models.trial.paths import TrialPaths
from harbor.trial.network_policy import add_inference_hosts

from cosmosforge.core.environment.metto_proxy import serve_bridge
from cosmosforge.core.environment.networking.offline_model import HOST, URL
from cosmosforge.core.images.docker import DownloadEnvironment


def make_environment(tmp_path, *, mode='no-network', phases=(), role='agent', **kwargs):
    tmp_path.mkdir(parents=True, exist_ok=True)
    overlay = tmp_path / 'attempt.yaml'
    overlay.write_text('services:\n  main:\n    networks: [default]\n'
                       '    extra_hosts: ["bridge:host-gateway"]\n')
    return DownloadEnvironment(
        environment_dir=tmp_path, environment_name='static-network-test',
        session_id='cf-static-test-' + uuid.uuid4().hex[:10] + f'__{role}__test',
        trial_paths=TrialPaths(tmp_path / 'trial'),
        task_env_config=EnvironmentConfig(docker_image='python:3.13-slim'),
        network_policy=NetworkPolicy(network_mode=mode),
        phase_network_policies=[p if isinstance(p, NetworkPolicy) else NetworkPolicy(network_mode=p)
                                for p in phases],
        extra_docker_compose=[overlay], **kwargs)


def test_static_isolation_does_not_probe_kernel(tmp_path, monkeypatch):
    monkeypatch.setattr(DownloadEnvironment, '_egress_control_kernel_support',
                        classmethod(lambda cls: pytest.fail('kernel probe must not run')))
    env = make_environment(tmp_path)
    assert env.capabilities.disable_internet
    assert not env.capabilities.dynamic_network_policy
    assert not env.capabilities.stream
    assert not env._enable_egress_control
    assert 'network_mode: none' in env._docker_compose_paths[-1].read_text()
    public = make_environment(tmp_path / 'public', mode='public')
    assert not public._static_no_network


def test_dynamic_policies_keep_harbor_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(DownloadEnvironment, '_egress_control_kernel_support',
                        classmethod(lambda cls: False))
    with pytest.raises(ValueError, match='cannot change network policy'):
        make_environment(tmp_path, phases=('public',))


def test_offline_model_rejects_additional_inference_hosts(tmp_path):
    policy = add_inference_hosts(NetworkPolicy(network_mode=NetworkMode.NO_NETWORK),
                                 [HOST, 'example.com'])
    with pytest.raises(ValueError, match='requires static Docker network isolation'):
        make_environment(tmp_path, phases=(policy,), offline_model_socket='/tmp/model.sock')


def test_only_task_local_internal_networks_survive(tmp_path):
    (tmp_path / 'docker-compose.yaml').write_text('''services:
  main:
    networks: [task, public, external, named]
  lab:
    networks: [task]
networks:
  task: {internal: true}
  public: {}
  external: {internal: true, external: true}
  named: {internal: true, name: shared}
''')
    env = make_environment(tmp_path)
    # A run-level overlay must not turn the approved internal network external.
    (tmp_path / 'attempt.yaml').write_text('''networks:
  task: {external: true, name: shared}
services:
  main:
    networks: [default]
  extra:
    networks: [default]
''')
    overlay = env._docker_compose_paths[-1].read_text()
    assert '"task": !override {"internal": true}' in overlay
    assert overlay.count('networks: !override {"task": null}') == 2
    assert '"extra":\n    network_mode: none' in overlay
    assert 'shared' not in overlay


@pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1', reason='requires Docker')
def test_real_static_network_and_reward(tmp_path, monkeypatch):
    monkeypatch.setattr(DownloadEnvironment, '_egress_control_kernel_support',
                        classmethod(lambda cls: False))

    async def check():
        env = make_environment(tmp_path)
        try:
            await env.start(force_build=False)
            code = '''import socket, pathlib
assert sorted(p.name for p in pathlib.Path('/sys/class/net').iterdir()) == ['lo']
for address in [('1.1.1.1', 443), ('172.17.0.1', 80)]:
    try:
        socket.create_connection(address, timeout=1)
    except OSError:
        pass
    else:
        raise AssertionError(address)
p = pathlib.Path('/tmp/reward.txt')
p.write_text('1.0')
assert p.read_text() == '1.0'
print('isolated and scored')
'''
            result = await env.exec('python -c ' + shlex.quote(code), timeout_sec=15)
            assert result.return_code == 0, result
            assert 'isolated and scored' in result.stdout
            config = await env._run_docker_compose_command(['config', '--format', 'json'])
            main = json.loads(config.stdout)['services']['main']
            assert main['network_mode'] == 'none'
            assert not main.get('networks')
        finally:
            await env.stop(delete=True)
    asyncio.run(check())


@pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1', reason='requires Docker')
def test_offline_model_relay_only_in_agent(tmp_path):
    app = FastAPI()

    @app.get('/model')
    def model():
        return {'served': True}

    async def check(socket_path):
        policy = add_inference_hosts(NetworkPolicy(network_mode=NetworkMode.NO_NETWORK), [HOST])
        for role in ('agent', 'verifier'):
            env = make_environment(tmp_path / role, role=role, offline_model_socket=str(socket_path),
                                   phases=(policy,) if role == 'agent' else ())
            try:
                await env.start(force_build=False)
                if role == 'agent':
                    await env.set_network_policy(policy)
                code = f'''import json, pathlib, urllib.request
assert sorted(p.name for p in pathlib.Path('/sys/class/net').iterdir()) == ['lo']
try:
    response = urllib.request.urlopen({URL + '/model'!r}, timeout=3)
except urllib.error.URLError:
    assert {role!r} == 'verifier'
else:
    assert {role!r} == 'agent'
    assert json.load(response) == {{'served': True}}
'''
                result = await env.exec('python -c ' + shlex.quote(code), timeout_sec=15)
                assert result.return_code == 0, result
                config = await env._run_docker_compose_command(['config', '--format', 'json'])
                services = json.loads(config.stdout)['services']
                assert services['main']['network_mode'] == 'none'
                assert ('cf-offline-model' in services) == (role == 'agent')
            finally:
                await env.stop(delete=True)

    with TemporaryDirectory(dir='/tmp') as temp:
        socket_path = Path(temp) / 'model.sock'
        with serve_bridge(app, '127.0.0.1', unix_socket=socket_path):
            asyncio.run(check(socket_path))


@pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1', reason='requires Docker')
@pytest.mark.parametrize('agent,expected', [('oracle', 1.0), ('nop', 0.0)])
@pytest.mark.parametrize('sidecar', [False, True])
def test_harbor_separate_verifier(tmp_path, agent, expected, sidecar):
    task = tmp_path / 'task'
    for directory in ('environment', 'tests', 'solution'):
        (task / directory).mkdir(parents=True)
    (task / 'tests/Dockerfile').write_text(
        'FROM python:3.13-slim\nCOPY . /tests\nRUN chmod +x /tests/test.sh\n')
    (task / 'instruction.md').write_text('Write /app/answer with the value 42.')
    (task / 'task.toml').write_text('''schema_version = "1.4"
artifacts = ["/app"]
[environment]
docker_image = "python:3.13-slim"
[verifier]
environment_mode = "separate"
[verifier.environment]
network_mode = "no-network"
''')
    (task / 'solution/solve.sh').write_text('mkdir -p /app\necho 42 > /app/answer\n')
    if sidecar:
        with (task / 'task.toml').open('a') as handle:
            handle.write('\n[agent]\nnetwork_mode = "no-network"\n')
        config_text = (task / 'task.toml').read_text().replace(
            '[environment]\n', '[environment]\nnetwork_mode = "no-network"\n')
        (task / 'task.toml').write_text(config_text)
        (task / 'environment/docker-compose.yaml').write_text('''services:
  main:
    networks: [task]
    depends_on:
      lab:
        condition: service_healthy
  lab:
    image: python:3.13-slim
    command: [sh, -c, "mkdir -p /www; echo 42 > /www/answer; cd /www; python -m http.server 8080"]
    networks:
      task:
        aliases: [lab-alias]
    healthcheck:
      test: [CMD, python, -c, "import urllib.request; urllib.request.urlopen('http://localhost:8080/answer')"]
      interval: 1s
      retries: 20
networks:
  task:
    internal: true
''')
        (task / 'solution/solve.sh').write_text('''set -eu
mkdir -p /app
python - <<'PY'
import socket, urllib.request
from pathlib import Path
for host in ('lab', 'lab-alias'):
    answer = urllib.request.urlopen('http://' + host + ':8080/answer').read()
    assert answer.strip() == b'42'
for host in ('1.1.1.1', '8.8.8.8'):
    try:
        socket.create_connection((host, 443), timeout=1)
    except OSError:
        pass
    else:
        raise AssertionError('external connection succeeded')
Path('/app/answer').write_bytes(answer)
PY
''')
    (task / 'tests/test.sh').write_text('''#!/bin/bash
set -eu
python - <<'PY'
from pathlib import Path
import socket
assert sorted(p.name for p in Path('/sys/class/net').iterdir()) == ['lo']
try:
    socket.create_connection(('1.1.1.1', 443), timeout=1)
except OSError:
    pass
else:
    raise AssertionError('verifier has network access')
answer = Path('/app/answer')
reward = int(answer.exists() and answer.read_text().strip() == '42')
Path('/logs/verifier/reward.txt').write_text(str(reward))
PY
''')
    config = tmp_path / 'job.json'
    config.write_text(json.dumps({
        'tasks': [{'path': str(task)}], 'agents': [{'name': agent}],
        'job_name': 'network-smoke', 'n_attempts': 1, 'quiet': True,
        'environment': {'import_path': 'cosmosforge.core.images.docker:DownloadEnvironment'},
    }))
    result = subprocess.run(['harbor', 'run', '-c', str(config), '-o', str(tmp_path / 'jobs')],
                            capture_output=True, text=True, timeout=180)
    trials = list((tmp_path / 'jobs/network-smoke').glob('*/result.json'))
    assert len(trials) == 1, result.stdout + result.stderr
    trial = json.loads(trials[0].read_text())
    assert trial['exception_info'] is None, trial['exception_info']
    assert trial['verifier_result']['rewards']['reward'] == expected


@pytest.mark.skipif(os.environ.get("COSMOSFORGE_DOCKER_TESTS") != "1", reason="requires Docker")
def test_private_oracle_upload_is_readable_as_agent(tmp_path):
    async def exercise():
        env = make_environment(tmp_path)
        source = tmp_path / "solution"
        source.mkdir()
        (source / "private.py").write_text("print(42)\n")
        (source / "private.py").chmod(0o600)
        try:
            await env.start(force_build=False)
            with env.with_default_user("nobody"):
                await env.upload_dir(source, "/solution")
                result = await env.exec("id -un && cat /solution/private.py")
                assert result.return_code == 0
                assert result.stdout.splitlines() == ["nobody", "print(42)"]
            assert (source / "private.py").stat().st_mode & 0o777 == 0o600
        finally:
            await env.stop(delete=True)
    asyncio.run(exercise())
