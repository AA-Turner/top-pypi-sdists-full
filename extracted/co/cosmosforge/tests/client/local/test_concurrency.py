import json

import httpx
import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.local import configuration, settings


@pytest.fixture
def policy(tmp_path, monkeypatch):
    cfg = {'root': str(tmp_path), 'port': 18089, 'token': 'test'}
    monkeypatch.setattr(settings, 'read', lambda: cfg)
    monkeypatch.setattr(configuration, 'read', lambda: cfg)
    path = tmp_path / 'state/scheduler.json'
    settings.private_json(path, {'priority_users': [], 'users': {},
        'pools': {name: {'global': 1, 'default_user': 1} for name in ('docker', 'k8s')}})
    monkeypatch.setattr(configuration.httpx, 'get', lambda *a, **k:
        httpx.Response(200, json={'root': str(tmp_path), 'live_concurrency': True}))
    return path


def test_change_limit_atomically_without_restarting_tasks(policy):
    original_inode = policy.stat().st_ino
    result = CliRunner().invoke(cli.app, ['local', 'config', '--concurrency', '4'])
    assert result.exit_code == 0, result.output
    data = json.loads(policy.read_text())
    assert data['pools']['docker'] == {'global': 4, 'default_user': 4}
    assert data['users']['local']['docker'] == 4
    assert data['pools']['k8s']['global'] == 1
    assert policy.stat().st_ino != original_inode
    assert policy.stat().st_mode & 0o077 == 0
    result = CliRunner().invoke(cli.app, ['local', 'config'])
    assert 'concurrency: 4' in result.output


def test_reject_old_runtime_without_changing_limit(policy, monkeypatch):
    before = policy.read_bytes()
    monkeypatch.setattr(configuration.httpx, 'get', lambda *a, **k:
        httpx.Response(200, json={'root': str(policy.parent.parent), 'version': '0.7.0'}))
    result = CliRunner().invoke(cli.app, ['local', 'config', '--concurrency', '4'])
    assert result.exit_code == 2 and 'upgrade' in result.output
    assert policy.read_bytes() == before


@pytest.mark.parametrize('value', ['0', '-1', '1.5'])
def test_invalid_concurrency_cannot_change_policy(policy, value):
    before = policy.read_bytes()
    result = CliRunner().invoke(cli.app, ['local', 'config', '--concurrency', value])
    assert result.exit_code == 2
    assert policy.read_bytes() == before


def test_stopped_service_accepts_configuration(policy, monkeypatch):
    def stopped(*a, **k):
        raise httpx.ConnectError('stopped')
    monkeypatch.setattr(configuration.httpx, 'get', stopped)
    result = CliRunner().invoke(cli.app, ['local', 'config', '--concurrency', '3'])
    assert result.exit_code == 0, result.output
    assert json.loads(policy.read_text())['pools']['docker']['global'] == 3
