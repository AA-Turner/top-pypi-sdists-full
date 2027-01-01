import io
import json
import tarfile
import uuid
from pathlib import Path

import pytest
from typer.testing import CliRunner
from cosmosforge.client import cli
from cosmosforge.client.train import remote, commands, payload


@pytest.fixture
def storage(tmp_path, monkeypatch):
    root = tmp_path / 'oss'; root.mkdir()
    home = tmp_path / 'home'; home.mkdir()
    monkeypatch.setattr(remote, 'STORAGE', root)
    monkeypatch.setattr(remote, 'HOME', home)
    monkeypatch.setattr(Path, 'is_mount', lambda self: self == root)
    return root


def task(tmp_path, label='task-a'):
    p = tmp_path / label; p.mkdir()
    (p / 'task.toml').write_text('[environment]\ndocker_image="ubuntu"\n')
    (p / 'instruction.md').write_text('Do something')
    (p / 'empty').mkdir()
    (p / 'run.sh').write_text('#!/bin/sh\n'); (p / 'run.sh').chmod(0o755)
    return p


def upload(p, **kwargs):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w') as archive:
        archive.add(p, arcname=p.name)
    stream.seek(0)
    request = {'action': 'upload', 'folder': 'dataset', 'tasks': [p.name],
               'operation_id': uuid.uuid4().hex, 'bytes': 100,
               'manifests': {p.name: payload.inventory(p)}, **kwargs}
    return remote.run(request, stream)


def test_upload_conflict_replace_and_delete(storage, tmp_path):
    p = task(tmp_path)
    result = upload(p)
    dest = Path(result['path']) / p.name
    assert payload.inventory(dest) == payload.inventory(p)
    with pytest.raises(ValueError, match='already exists'):
        upload(p)
    (p / 'instruction.md').write_text('Changed')
    upload(p, replace=True)
    assert (dest / 'instruction.md').read_text() == 'Changed'
    request = {'action': 'preview', 'folder': 'dataset', 'tasks': [p.name]}
    preview = remote.run(request, None)
    (dest / 'new').write_text('new')
    with pytest.raises(ValueError, match='changed'):
        remote.run({**request, 'action': 'delete', 'revision': preview['revision']}, None)
    preview = remote.run(request, None)
    remote.run({**request, 'action': 'delete', 'revision': json.loads(json.dumps(preview['revision'])),
                'operation_id': uuid.uuid4().hex}, None)
    assert not dest.exists()


def test_incomplete_upload_not_published(storage, tmp_path):
    p = task(tmp_path)
    manifest = payload.inventory(p)
    manifest.append({'path': 'missing', 'bytes': 1, 'directory': False, 'executable': False})
    with pytest.raises(ValueError, match='Incomplete upload'):
        upload(p, manifests={p.name: manifest})
    result = remote.run({'action': 'list', 'folder': 'dataset'}, None)
    assert result['items'] == []
    assert result['operation']['state'] == 'failed'


@pytest.mark.parametrize('folder', ['../other', '/tmp', 'a/b', '.', ''])
def test_path_escape(storage, folder):
    with pytest.raises(ValueError):
        remote.run({'action': 'delete', 'folder': folder}, None)


def test_symlink_rejected(storage, tmp_path):
    p = task(tmp_path)
    (p / 'link').symlink_to('/etc/passwd')
    with pytest.raises(ValueError, match='regular files'):
        payload.inventory(p)


@pytest.mark.parametrize("command", ["submit", "submit-folder"])
def test_legacy_train_upload_directs_users_to_collect(tmp_path, monkeypatch, command):
    p = task(tmp_path)
    monkeypatch.setattr(cli, 'load_config', lambda: pytest.fail('HTTP config accessed'))
    monkeypatch.setattr(commands.transport, 'call', lambda *a, **kw: pytest.fail('Storage accessed'))
    result = CliRunner().invoke(cli.app, [command, str(p), '--name', 'dataset', '--train'])
    assert result.exit_code == 2
    assert 'cf collect' in result.output


def test_tar_traversal_rejected(tmp_path):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w') as archive:
        entry = tarfile.TarInfo('task/../../outside'); entry.size = 1
        archive.addfile(entry, io.BytesIO(b'x'))
    stream.seek(0)
    with pytest.raises(ValueError, match='Unsafe'):
        remote.unpack(stream, tmp_path, ['task'], {})
    assert not (tmp_path.parent / 'outside').exists()


def test_failed_replacement_keeps_old_task(storage, tmp_path):
    p = task(tmp_path)
    initial = upload(p)
    dest = Path(initial['path']) / p.name
    original = (dest / 'instruction.md').read_text()
    (p / 'instruction.md').write_text('Replacement')
    with pytest.raises(ValueError, match='Incomplete upload'):
        upload(p, replace=True, manifests={p.name: []})
    assert (dest / 'instruction.md').read_text() == original


def test_copy_failure_visible_and_retry_repairs(storage, tmp_path, monkeypatch):
    p = task(tmp_path)
    original_copy = remote.shutil.copyfile
    monkeypatch.setattr(remote.shutil, 'copyfile', lambda *a, **kw: (_ for _ in ()).throw(OSError('disk failure')))
    with pytest.raises(OSError, match='disk failure'):
        upload(p)
    result = remote.run({'action': 'list', 'folder': 'dataset'}, None)
    assert result['operation']['state'] == 'failed'
    assert result['operation']['incomplete_tasks'] == ['task-a']
    monkeypatch.setattr(remote.shutil, 'copyfile', original_copy)
    upload(p, replace=True)
    result = remote.run({'action': 'list', 'folder': 'dataset'}, None)
    assert result['operation']['state'] == 'completed'
    assert result['operation']['incomplete_tasks'] == []


def test_unmounted_storage_refused(storage, monkeypatch):
    monkeypatch.setattr(Path, 'is_mount', lambda self: False)
    with pytest.raises(ValueError, match='mount is unavailable'):
        remote.run({'action': 'check'}, None)


def test_owner_lock_prevents_concurrent_mutation(storage):
    import fcntl
    remote.run({'action': 'check'}, None)
    with (remote.HOME / '.cosmosforge-train' / 'lock').open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(ValueError, match='Another train operation'):
            remote.run({'action': 'list'}, None)


def test_oss_synthetic_modes_do_not_fail_content_check(storage, tmp_path, monkeypatch):
    p = task(tmp_path)
    original = remote.inventory
    def synthetic(root):
        rows = original(root)
        if str(root).startswith(str(storage)):
            for row in rows:
                if not row['directory']:
                    row['executable'] = True
        return rows
    monkeypatch.setattr(remote, 'inventory', synthetic)
    result = upload(p)
    assert result['state'] == 'completed'
    assert 'instruction.md' in result['permission_warnings']['task-a']
    assert 'run.sh' in result['source_executable_files']['task-a']


def test_stored_size_mismatch_reports_path(tmp_path):
    p = task(tmp_path)
    expected = payload.inventory(p)
    (p / 'instruction.md').write_text('truncated')
    with pytest.raises(ValueError, match='instruction.md: bytes expected'):
        remote.verify_stored(p, expected)


def test_stored_missing_file_reports_path(tmp_path):
    p = task(tmp_path)
    expected = payload.inventory(p)
    (p / 'instruction.md').unlink()
    with pytest.raises(ValueError, match='missing=.*instruction.md'):
        remote.verify_stored(p, expected)


def test_list_sizes_include_existing_tasks_not_last_upload(storage, tmp_path):
    a = task(tmp_path, 'a')
    upload(a)
    b = task(tmp_path, 'b')
    upload(b)
    total = sum(row['bytes'] for p in [a, b] for row in payload.inventory(p))
    result = remote.run({'action': 'list'}, None)
    assert result['items'][0]['size_bytes'] == total
    tasks = remote.run({'action': 'list', 'folder': 'dataset'}, None)
    assert sum(row['size_bytes'] for row in tasks['items']) == total
    names = remote.run({'action': 'list', 'include_sizes': False}, None)
    assert 'size_bytes' not in names['items'][0]
