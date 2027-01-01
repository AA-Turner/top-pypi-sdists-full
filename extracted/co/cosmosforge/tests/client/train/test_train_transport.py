import io
import os

from cosmosforge.client.train import transport


def test_openssh_protocol_and_no_api(tmp_path, monkeypatch):
    ssh = tmp_path / 'ssh'
    ssh.write_text('''#!/usr/bin/env python3
import json,sys
args=sys.argv[1:]
assert 'StrictHostKeyChecking=yes' in args
assert 'BatchMode=yes' in args
assert 'alice@example.com' in args
header=json.loads(sys.stdin.buffer.readline())
body=sys.stdin.buffer.read()
print(json.dumps({'action':header['action'],'bytes':len(body)}))
''')
    ssh.chmod(0o755)
    monkeypatch.setenv('PATH', str(tmp_path) + os.pathsep + os.environ['PATH'])
    monkeypatch.setattr(transport, 'load', lambda: {'host': 'example.com', 'user': 'alice',
                                                  'port': 22, 'identity_file': '/tmp/key'})
    assert transport.call({'action': 'upload'}, io.BytesIO(b'x' * 1000000)) == {
        'action': 'upload', 'bytes': 1000000}


def test_remote_progress_and_transfer_counts(tmp_path, monkeypatch):
    ssh = tmp_path / 'ssh'
    ssh.write_text('''#!/usr/bin/env python3
import sys,json
json.loads(sys.stdin.buffer.readline())
body=sys.stdin.buffer.read()
print('CF_PROGRESS '+json.dumps({'phase':'copy','completed':2,'total':2,'detail':'task/file'}),file=sys.stderr,flush=True)
print(json.dumps({'state':'completed','bytes':len(body)}))
''')
    ssh.chmod(0o755)
    monkeypatch.setenv('PATH', str(tmp_path) + os.pathsep + os.environ['PATH'])
    monkeypatch.setattr(transport, 'load', lambda: {'host': 'example.com', 'user': 'alice',
                                                  'port': 22, 'identity_file': '/tmp/key'})
    events = []
    def progress(phase, completed=0, total=None, detail=''):
        events.append((phase, completed, total, detail))
    result = transport.call({'action': 'upload'}, io.BytesIO(b'x' * 3000000), progress=progress)
    assert result['bytes'] == 3000000
    assert [e for e in events if e[0]=='upload'][-1][1:3] == (3000000,3000000)
    assert ('copy',2,2,'task/file') in events


def test_ssh_failure_preserves_error(tmp_path, monkeypatch):
    import pytest
    ssh = tmp_path / 'ssh'
    ssh.write_text('#!/bin/sh\necho "Permission denied" >&2\nexit 255\n')
    ssh.chmod(0o755)
    monkeypatch.setenv('PATH', str(tmp_path) + os.pathsep + os.environ['PATH'])
    monkeypatch.setattr(transport, 'load', lambda: {'host': 'example.com', 'user': 'alice',
                                                  'port': 22, 'identity_file': '/tmp/key'})
    with pytest.raises(ValueError, match='Permission denied'):
        transport.call({'action': 'upload'}, io.BytesIO(b'x' * 3000000), progress=lambda *a, **kw: None)
