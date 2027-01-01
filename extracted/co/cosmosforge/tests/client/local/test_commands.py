import json
from contextlib import contextmanager

import httpx
import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.local import settings


def configure(monkeypatch, tmp_path):
    path = tmp_path / 'local.json'
    monkeypatch.setenv('COSMOSFORGE_LOCAL_CONFIG', str(path))
    settings.private_json(path, {'port': 18989, 'token': 'local-test'})


def test_local_query_uses_direct_connection_and_restores_context(monkeypatch, tmp_path):
    configure(monkeypatch, tmp_path)
    captured = []
    @contextmanager
    def client(cfg):
        captured.append(cfg)
        yield httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json={})),
                           base_url='http://local')
    monkeypatch.setattr(cli, '_client', client)
    result = CliRunner().invoke(cli.app, ['local', 'runs', '--output', 'json'])
    assert result.exit_code == 0, result.output
    assert captured[0].direct and captured[0].host == '127.0.0.1'
    assert not settings.active.get()


def test_deleted_source_path_filter_and_json_identity(monkeypatch, tmp_path):
    configure(monkeypatch, tmp_path)
    source = str(tmp_path / 'deleted task')
    data = {'run-a': {'meta': {'source_path': source}},
            'run-b': {'meta': {'source_path': str(tmp_path / 'other')}}}
    @contextmanager
    def client(cfg):
        yield httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=data)),
                           base_url='http://local')
    monkeypatch.setattr(cli, '_client', client)
    result = CliRunner().invoke(cli.app, ['local', 'runs', '--path', source, '--output', 'json'])
    assert result.exit_code == 0, result.output
    assert list(json.loads(result.output)) == ['run-a']


@pytest.mark.parametrize('width', ['64', '112'])
def test_local_runs_shows_progress_for_every_task(monkeypatch, tmp_path, width):
    configure(monkeypatch, tmp_path)
    monkeypatch.setenv('COLUMNS', width)
    meta = {'source_path': str(tmp_path / 'civil-engineering'), 'checks': ['rubrics'],
            'source_tasks': {f'internal-{i}': f'example-task-{i:02}' for i in range(20)}}
    progress = [
        {'task_id': 'internal-0', 'check': 'rubrics', 'stage': 'harbor_trial'},
        {'task_id': 'internal-1', 'check': 'oracle-nop', 'stage': 'docker_build',
         'docker_step': '#7', 'instruction': 'RUN apt-get update'},
    ]
    run = {'meta': meta, 'state': 'running', 'total': 20, 'running': 8, 'queued': 12,
           'live_progress': progress}
    tasks = [{'task_id': key, 'state': 'running' if i < 8 else 'queued'}
             for i, key in enumerate(meta['source_tasks'])]

    def serve(request):
        if request.url.path == '/runs':
            return httpx.Response(200, json={'run-a': run})
        assert request.url.path == '/runs/run-a'
        assert request.url.params['include_report'] == 'false'
        return httpx.Response(200, json={**run, 'tasks': tasks})

    @contextmanager
    def client(cfg):
        yield httpx.Client(transport=httpx.MockTransport(serve), base_url='http://local')

    monkeypatch.setattr(cli, '_client', client)
    result = CliRunner().invoke(cli.app, ['local', 'runs', '--limit', '1'])
    assert result.exit_code == 0, result.output
    assert all(name in result.output for name in meta['source_tasks'].values())
    assert 'Harbor trial' in result.output and 'Docker build' in result.output
    assert 'Waiting to start' in result.output
    assert '0/20 done' in result.output and '12 queued' in result.output
    assert 'internal-' not in result.output


def test_docker_alias_and_conflicting_flags():
    runner = CliRunner()
    help_text = runner.invoke(cli.app, ['review', '--help']).output
    assert '--docker' in help_text and '--local' not in help_text
    for command in ('review', 'rollout'):
        for flags in (['--docker', '--k8s'], ['--docker', '--local']):
            result = runner.invoke(cli.app, [command, 'default/task', *flags])
            assert result.exit_code == 2 and 'cannot be combined' in result.output
    assert cli._submission_endpoint('/eval', False, False, True) == '/eval/local'


def test_local_rejects_backend_flags_before_submission():
    result = CliRunner().invoke(cli.app, ['local', 'review', '.', '--k8s'])
    assert result.exit_code == 2
