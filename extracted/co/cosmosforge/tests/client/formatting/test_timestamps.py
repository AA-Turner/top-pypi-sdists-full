from contextlib import contextmanager

import httpx
import pytest
from rich.console import Console
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.commands import catalog, overview, runs
from cosmosforge.client.formatting.timestamps import format_timestamp


@pytest.mark.parametrize(('stamp', 'expected'), [
    ('2026-11-27T11:25:02Z', '2026-11-27 19:25:02'),
    ('2026-11-27T11:25:02+00:00', '2026-11-27 19:25:02'),
    ('2026-11-27T19:25:02+08:00', '2026-11-27 19:25:02'),
    ('2026-11-27T06:25:02-05:00', '2026-11-27 19:25:02'),
    ('2026-12-31T20:25:02', '2027-01-01 04:25:02'),
    (None, '-'), ('', '-'), ('invalid', '-'), (123, '-'),
])
def test_timestamp_offsets_and_legacy_values(stamp, expected):
    assert format_timestamp(stamp) == expected


@pytest.mark.parametrize('width', [80, 240])
def test_run_times_in_both_layouts(monkeypatch, width):
    @contextmanager
    def client(_):
        with httpx.Client(base_url='http://test', transport=httpx.MockTransport(
            lambda _: httpx.Response(200, json={'run-one': {'meta': {
                'started_at': '2026-12-31T20:25:02Z'}}}))) as session:
            yield session

    monkeypatch.setattr(cli, '_client', client)
    monkeypatch.setattr(runs, 'load_config', lambda: None)
    monkeypatch.setattr(runs, 'Console', lambda: Console(width=width))
    result = CliRunner().invoke(cli.app, ['runs'])
    assert result.exit_code == 0, result.output
    assert '2027-01-01 04:25' in result.output
    assert 'UTC+8' in result.output
    raw = CliRunner().invoke(cli.app, ['runs', '--output', 'json'])
    assert '2026-12-31T20:25:02Z' in raw.output


@pytest.mark.parametrize('width', [80, 240])
@pytest.mark.parametrize('folders', [False, True])
def test_catalog_times_in_both_layouts(monkeypatch, capsys, width, folders):
    monkeypatch.setattr(catalog, 'Console', lambda: Console(width=width))
    stamp = '2026-11-27T11:25:02Z'
    response = httpx.Response(200, json=[{
        'name' if folders else 'task_id': 'example',
        'latest_uploaded_at' if folders else 'uploaded_at': stamp}])
    catalog.display(response, folders=folders)
    output = capsys.readouterr().out
    assert '2026-11-27 19:25' in output
    assert 'UTC+8' in output
    catalog.display(response, folders=folders, output='json')
    assert stamp in capsys.readouterr().out


def test_overview_error_timestamp(monkeypatch):
    stamp = '2026-11-27T11:25:02Z'
    data = {'local_resources': {'cpu_percent': None, 'memory': None},
            'backends': {}, 'users': [], 'recent_errors': {'total': 1, 'runs': [{
                'run_id': 'run-one', 'user': 'alice', 'kind': 'rollout',
                'backends': ['k8s'], 'failed_tasks': 1, 'latest_error_at': stamp}]}}

    @contextmanager
    def client(_):
        with httpx.Client(base_url='http://test', transport=httpx.MockTransport(
            lambda _: httpx.Response(200, json=data))) as session:
            yield session

    monkeypatch.setattr(cli, '_client', client)
    monkeypatch.setattr(overview, 'load_config', lambda: None)
    monkeypatch.setattr(overview, 'Console', lambda: Console(width=160))
    result = CliRunner().invoke(cli.app, ['runs', '--overview'])
    assert result.exit_code == 0, result.output
    assert '2026-11-27 19:25:02' in result.output
    assert 'Latest error (UTC+8)' in result.output
    raw = CliRunner().invoke(cli.app, ['runs', '--overview', '--output', 'json'])
    assert stamp in raw.output
