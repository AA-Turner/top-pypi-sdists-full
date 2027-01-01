import json
import subprocess
from types import SimpleNamespace
import pytest
from cosmosforge.core.images.auth import login


@pytest.mark.parametrize('error', ['unauthorized', 'denied', 'x509 certificate invalid', 'unknown failure'])
def test_permanent_failure_is_not_retried(tmp_path, monkeypatch, capsys, error):
    path = tmp_path / 'token'
    path.write_text(json.dumps({'u': 'user-secret', 'p': 'password-secret'}))
    calls = []
    def run(args, **kw):
        calls.append(args)
        assert kw['input'] == 'password-secret\n'
        assert 'password-secret' not in args
        return SimpleNamespace(returncode=1, stdout='', stderr=error + ' password-secret')
    monkeypatch.setattr(login.subprocess, 'run', run)
    assert login.login(path, 'registry', str(tmp_path)) == 1
    assert len(calls) == 1
    assert 'password-secret' not in capsys.readouterr().err


def test_transient_login_recovers_without_push(tmp_path, monkeypatch):
    p = tmp_path / 'token'; p.write_text('{"u":"u","p":"secret"}')
    calls = []
    def run(args, **kw):
        calls.append(args)
        return SimpleNamespace(returncode=len(calls) < 3, stdout='', stderr='connection reset')
    monkeypatch.setattr(login.subprocess, 'run', run)
    monkeypatch.setattr(login.time, 'sleep', lambda _: None)
    assert login.login(p, 'registry', str(tmp_path)) == 0
    assert len(calls) == 3 and all(c[1] == 'login' for c in calls)


def test_timeout_is_bounded_and_redacted(tmp_path, monkeypatch, capsys):
    p = tmp_path / 'token'; p.write_text('{"u":"u","p":"secret"}')
    calls = []
    def run(args, **kw):
        calls.append(kw['timeout'])
        raise subprocess.TimeoutExpired(args, 45, stderr='secret')
    monkeypatch.setattr(login.subprocess, 'run', run)
    monkeypatch.setattr(login.time, 'sleep', lambda _: None)
    assert login.login(p, 'registry', str(tmp_path)) == 1
    assert calls == [45, 45, 45]
    assert 'secret' not in capsys.readouterr().err
