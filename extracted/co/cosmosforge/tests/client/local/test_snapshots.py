import tarfile
from pathlib import Path

import pytest

from cosmosforge.client.local.submission import pack


def task(root):
    root.mkdir(parents=True)
    (root / 'task.toml').write_text('version = "1.0"')
    (root / 'instruction.md').write_text('Original instruction')
    return root


def test_snapshot_is_independent_and_retains_absolute_source(tmp_path):
    source = task(tmp_path / 'space task')
    archive = tmp_path / 'snapshot.tar.gz'
    meta = pack(source, archive)
    (source / 'instruction.md').write_text('Changed')
    assert meta['source_path'] == str(source)
    assert meta['source_tasks'] == {'task-000000': '.'}
    with tarfile.open(archive) as bundle:
        assert bundle.extractfile('task-000000/instruction.md').read() == b'Original instruction'


def test_folder_is_sorted_and_not_recursively_discovered(tmp_path):
    root = tmp_path / 'folder'
    task(root / 'z')
    task(root / 'a')
    task(root / 'nested' / 'hidden')
    meta = pack(root, tmp_path / 'snapshot.tar.gz')
    assert list(meta['source_tasks'].values()) == ['a', 'z']


def test_symlink_escape_rejected(tmp_path):
    source = task(tmp_path / 'task')
    (source / 'secret').symlink_to('/etc/passwd')
    with pytest.raises(ValueError, match='regular files'):
        pack(source, tmp_path / 'snapshot.tar.gz')


def test_source_change_during_pack_rejected(tmp_path, monkeypatch):
    source = task(tmp_path / 'task')
    original = tarfile.TarFile.add
    def mutate(self, name, *args, **kwargs):
        result = original(self, name, *args, **kwargs)
        if Path(name).name == 'instruction.md':
            Path(name).write_text('Changed during packing')
        return result
    monkeypatch.setattr(tarfile.TarFile, 'add', mutate)
    with pytest.raises(ValueError, match='changed'):
        pack(source, tmp_path / 'snapshot.tar.gz')
