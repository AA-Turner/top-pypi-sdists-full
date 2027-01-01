import os
from pathlib import Path
from time import monotonic, sleep

import pytest

from cosmosforge.core.images.auth import publication


def test_authentication_failure_refreshes_once_within_budget(tmp_path, monkeypatch):
    log = tmp_path / 'push.log'
    elapsed = [0]
    calls = []
    env = {'DOCKER_HOST': 'unix:///builder.sock'}
    monkeypatch.setattr(publication, 'monotonic', lambda: elapsed[0])
    def run(command, path, **options):
        calls.append(options)
        if len(calls) == 1:
            elapsed[0] = 25
            path.write_text('layer: Pushed\nunauthorized: authentication required\n')
            raise RuntimeError('push failed')
    monkeypatch.setattr(publication, '_run', run)
    publication.publish('helper', 'image', 'repository', log, env, refresh_auth=True, timeout=100)
    assert len(calls) == 2 and calls[1]['timeout'] == 75
    assert calls[1]['env']['COSMOSFORGE_REFRESH_REGISTRY_AUTH'] == '1'
    assert calls[1]['env']['DOCKER_HOST'] == env['DOCKER_HOST']
    assert 'COSMOSFORGE_REFRESH_REGISTRY_AUTH' not in env


@pytest.mark.parametrize('message,expected', [
    ('错误: docker login 失败\n', 2),
    ('Registry login attempt 1/3: authentication_required\nRegistry login failed\n', 2),
    ('Registry login attempt 1/3: authentication_denied\nRegistry login failed\n', 1),
    ('Registry login attempt 1/3: tls_certificate_error\nRegistry login failed\n', 1),
    ('unauthorized: authentication required\n', 2),
    ('error from registry: failed to authorize: failed to fetch oauth token: '
     'unexpected status from GET request to https://dockerauth.cn-beijing.aliyuncs.com/auth?'
     'scope=repository%3Acosmosforge%2Fexample%3Apull%2Cpush: 401 Unauthorized\n'
     '错误: docker push 失败\n', 2),
    ('error from registry: failed to authorize: failed to fetch oauth token: '
     'unexpected status from GET request to https://example.com/auth: 403 Forbidden\n', 1),
    ('denied: requested access is denied\n', 1),
])
def test_repeated_denial_is_bounded(tmp_path, monkeypatch, message, expected):
    calls = []
    def run(command, path, **options):
        calls.append(options)
        path.write_text(message)
        raise RuntimeError('push failed')
    monkeypatch.setattr(publication, '_run', run)
    with pytest.raises(RuntimeError):
        publication.publish('helper', 'image', 'repo', tmp_path / 'push.log', {}, refresh_auth=True)
    assert len(calls) == expected


def test_historical_auth_error_does_not_trigger_refresh(tmp_path, monkeypatch):
    log = tmp_path / 'push.log'
    log.write_text('unauthorized: authentication required\n')
    calls = []
    def run(command, path, **options):
        calls.append(options)
        with path.open('a') as stream:
            stream.write('different failure\n')
        raise RuntimeError('push failed')
    monkeypatch.setattr(publication, '_run', run)
    with pytest.raises(RuntimeError):
        publication.publish('helper', 'image', 'repo', log, {}, refresh_auth=True)
    assert len(calls) == 1


def test_timeout_kills_helper_children(tmp_path):
    pidfile = tmp_path / 'child.pid'
    helper = tmp_path / 'push'
    helper.write_text(f'#!/bin/sh\nsleep 60 &\necho $! > "{pidfile}"\nwait\n')
    helper.chmod(0o700)
    with pytest.raises(publication.RegistryPushInterrupted, match="exceeded"):
        publication.publish(str(helper), 'image', 'repo', tmp_path / 'push.log',
                            os.environ, timeout=0.5)
    child = Path('/proc') / pidfile.read_text().strip() / 'stat'
    deadline = monotonic() + 3
    while monotonic() < deadline:
        try:
            if child.read_text().split(') ', 1)[1][0] == 'Z':
                return
        except (FileNotFoundError, ProcessLookupError):
            return
        sleep(0.01)
    pytest.fail('Helper descendant survived the push timeout')
