from contextlib import contextmanager

import httpx
import pytest
from typer.testing import CliRunner
from cosmosforge.client import cli
from cosmosforge.client.commands import storage


@pytest.mark.parametrize('kind', ['run', 'task'])
def test_storage_top_ranks_across_pages_and_displays_metadata(monkeypatch, kind):
    largest, second = ('run-large', 'run-second') if kind == 'run' else ('batch/large', 'legacy')

    def handler(request):
        path = request.url.path
        if path == '/storage/resources':
            assert request.url.params['kind'] == kind
            if request.url.params['cursor'] == '0':
                return httpx.Response(200, json={'items': [
                    {'id': 'small', 'allocated_bytes': 900},
                    {'id': second, 'allocated_bytes': 1_000_000},
                ], 'next_cursor': 100})
            assert request.url.params['cursor'] == '100'
            return httpx.Response(200, json={'items': [
                {'id': largest, 'allocated_bytes': 2_500_000},
            ], 'next_cursor': None})
        if path == '/tasks' and kind == 'task':
            return httpx.Response(200, json=[{'task_id': largest, 'uploaded_at': '2026-01-02T03:04:05Z'}])
        if path in {f'/runs/{largest}', f'/runs/{second}'} and kind == 'run':
            assert request.url.params['include_report'] == 'false'
            meta = ({'task_id': 'batch', 'task_ids': ['batch/a', 'batch/b'],
                     'started_at': '2026-01-02T11:04:05+08:00'} if path.endswith(largest)
                    else {'task_id': 'legacy'})
            return httpx.Response(200, json={'meta': meta})
        pytest.fail(f'Unexpected request {request.url}')

    @contextmanager
    def client(_):
        with httpx.Client(transport=httpx.MockTransport(handler), base_url='http://test') as session:
            yield session

    monkeypatch.setattr(cli, '_client', client)
    monkeypatch.setattr(cli, 'load_config', lambda: None)
    result = CliRunner().invoke(cli.app, ['storage', 'top', '--kind', kind, '-k', '2'])
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert 'Size (MB)' in lines[0]
    assert 'UTC+8' in lines[0]
    assert all(value in lines[1] for value in (largest, 'batch', '2026-01-02 11:04:05', '2.50'))
    assert all(value in lines[2] for value in (second, 'default', '1.00'))
    assert len(lines) == 3


def test_preview_never_executes(monkeypatch):
    calls=[]
    def request(method,path,**kwargs):
        calls.append(path)
        return {'plan_id':'p','eligible':True,'estimated_reclaimable_bytes':100}
    monkeypatch.setattr(storage,'request',request)
    result=CliRunner().invoke(cli.app,['delete','run','run-one','--dry-run'])
    assert result.exit_code==0,result.output
    assert calls==['/storage/deletion-plans']


def test_confirmed_delete_and_poll(monkeypatch):
    calls=[]
    def request(method,path,**kwargs):
        calls.append(path)
        if path.endswith('deletion-plans'): return {'plan_id':'p','eligible':True}
        if path.endswith('deletions'):
            assert kwargs['json']['plan_id']=='p'
            assert kwargs['headers']['Idempotency-Key']
            return {'operation_id':'o','state':'pending'}
        return {'operation_id':'o','state':'completed'}
    monkeypatch.setattr(storage,'request',request)
    monkeypatch.setattr(storage.time,'sleep',lambda _:None)
    result=CliRunner().invoke(cli.app,['delete','folder','batch','--cascade','--yes','--wait'])
    assert result.exit_code==0,result.output
    assert 'OPERATION_ID=o' in result.output
    assert calls[-1]=='/storage/operations/o'
