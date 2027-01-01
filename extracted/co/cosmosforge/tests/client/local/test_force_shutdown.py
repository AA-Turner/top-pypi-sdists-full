import json
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.local import runtime
from cosmosforge.client.local.lifecycle import force


def test_scope_requires_path_boundary(tmp_path):
    root = tmp_path / 'state'
    def container(path):
        return {'Config': {'Labels': {'com.docker.compose.project.config_files': path}}}
    assert force.owned_container(container(str(root / 'runs/a/compose.yaml')), root)
    assert not force.owned_container(container(str(tmp_path / 'state-other/compose.yaml')), root)
    assert not force.owned_container(container('/other/compose.yaml'), root)


def test_force_orders_stop_cleanup_terminal_write_and_down(monkeypatch, tmp_path):
    cfg = {'root': str(tmp_path), 'project': 'test', 'socket': '/docker.sock'}
    events = []
    monkeypatch.setattr(runtime.settings, 'read', lambda: cfg)
    monkeypatch.setattr(runtime, 'compose', lambda c, *args: events.append(args))
    monkeypatch.setattr(force, 'cleanup', lambda c: events.append(('cleanup',)) or 2)
    monkeypatch.setattr(force, 'docker', lambda c, *a, **k: events.append(('sql',)) or None)
    result = CliRunner().invoke(cli.app, ['local', 'down', '--force'])
    assert result.exit_code == 0, result.output
    assert events == [('stop', '--timeout', '5', 'api', 'worker'), ('cleanup',),
        ('up', '-d', '--no-deps', '--no-build', '--wait', 'db'), ('sql',),
        ('down', '--timeout', '5')]
    assert "WHERE state='running'" in force.SQL


def test_cleanup_failure_keeps_database_and_reports_incomplete(monkeypatch, tmp_path):
    cfg = {'root': str(tmp_path), 'project': 'test', 'socket': '/docker.sock'}
    events=[]
    monkeypatch.setattr(runtime, 'compose', lambda c,*a: events.append(a))
    monkeypatch.setattr(force, 'cleanup', lambda c: (_ for _ in ()).throw(RuntimeError('busy')))
    with pytest.raises(Exception, match='Forced shutdown incomplete'):
        force.stop(cfg)
    assert len(events)==1


def test_missing_logs_does_not_block_owned_container_removal(tmp_path, monkeypatch):
    (tmp_path/'state').mkdir()
    calls=[]
    def docker(cfg,*args,**kwargs):
        calls.append(args)
        data=''
        code=0
        if args==('ps','-aq'):data='owned\nother\n'
        if args[0]=='inspect':
            prefix=tmp_path/'state' if args[1]=='owned' else tmp_path/'state-other'
            data=json.dumps([{'Id':args[1],'Config':{'Labels':{
                'com.docker.compose.project.config_files':str(prefix/'runs/a/task.yaml')}}}])
        if args[0]=='cp':code=1
        return SimpleNamespace(stdout=data,stderr='No /logs',returncode=code)
    monkeypatch.setattr(force,'docker',docker)
    assert force.cleanup({'root':str(tmp_path)})==1
    assert ('rm','-f','owned') in calls
    assert ('rm','-f','other') not in calls
