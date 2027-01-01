import errno
from pathlib import Path

import pytest

from cosmosforge.core.images import tasks, assets
from cosmosforge import config


def test_assets_share_blocks_and_are_removed_on_build_failure(tmp_path):
    binary = tmp_path / 'claude'
    binary.write_bytes(b'operator binary')
    alias = tmp_path / 'current'
    alias.symlink_to(binary)
    extra = tmp_path / 'overlay'
    extra.mkdir()
    (extra / 'Dockerfile').write_text('FROM example')
    with pytest.raises(RuntimeError):
        with tasks.overlay_assets(extra, [(alias, 'claude')]):
            assert (extra / 'claude').stat().st_ino == binary.stat().st_ino
            assert not (extra / 'claude').is_symlink()
            raise RuntimeError('Docker failed')
    assert not (extra / 'claude').exists()
    assert binary.read_bytes() == b'operator binary'
    assert (extra / 'Dockerfile').exists()


def test_cross_device_fallback_is_temporary(tmp_path, monkeypatch):
    source = tmp_path / 'source'
    source.write_bytes(b'input')
    extra = tmp_path / 'overlay'
    extra.mkdir()
    def cross_device(*args):
        raise OSError(errno.EXDEV, 'different filesystem')
    monkeypatch.setattr(config, 'SERVER_ROOT', tmp_path / 'absent-server')
    monkeypatch.setattr(assets.os, 'link', cross_device)
    with tasks.overlay_assets(extra, [(source, 'codex')]):
        assert (extra / 'codex').read_bytes() == b'input'
    assert not (extra / 'codex').exists()
    assert source.exists()


def test_cross_device_server_builds_copy_once_and_share_cached_input(tmp_path, monkeypatch):
    source = tmp_path / 'operator-binary'
    source.write_bytes(b'first version')
    root = tmp_path / 'server'
    root.mkdir()
    monkeypatch.setattr(config, 'SERVER_ROOT', root)
    original_link = assets.os.link
    original_copy = assets.shutil.copy2
    copied = []
    def link(src, dest):
        if Path(src) == source:
            raise OSError(errno.EXDEV, 'operator binary is on root filesystem')
        original_link(src, dest)
    def copy(src, dest):
        copied.append(str(src))
        return original_copy(src, dest)
    monkeypatch.setattr(assets.os, 'link', link)
    monkeypatch.setattr(assets.shutil, 'copy2', copy)
    inodes = []
    for index in range(2):
        extra = root / f'run-{index}'
        extra.mkdir()
        with tasks.overlay_assets(extra, [(source, 'claude')]):
            inodes.append((extra / 'claude').stat().st_ino)
        assert not (extra / 'claude').exists()
    assert inodes[0] == inodes[1]
    assert len(copied) == 1
    source.write_bytes(b'updated binary version')
    with tasks.overlay_assets(extra, [(source, 'claude')]):
        assert (extra / 'claude').read_bytes() == b'updated binary version'
    assert len(copied) == 2


@pytest.mark.parametrize("recovers", [True, False])
def test_overlay_timeout_retries_within_original_budget(tmp_path, monkeypatch, recovers):
    elapsed = 0
    budgets = []
    log = tmp_path / "overlay.log"
    log.touch()

    def wait(seconds):
        nonlocal elapsed
        elapsed += seconds

    def run(args, path, *, env, timeout):
        assert path == log
        budgets.append(timeout)
        if len(budgets) == 1 or not recovers:
            wait(timeout)
            raise tasks.builder.BuildTimeout(args, timeout, path)

    monkeypatch.setattr(tasks, "monotonic", lambda: elapsed)
    monkeypatch.setattr(tasks, "sleep", wait)
    monkeypatch.setattr(tasks.builder, "run", run)
    if recovers:
        tasks._build_overlay("image:v1", tmp_path, log, None)
        assert elapsed == 122
    else:
        with pytest.raises(tasks.builder.BuildTimeout, match="600s"):
            tasks._build_overlay("image:v1", tmp_path, log, None)
        assert elapsed == 600
    assert budgets == [120, 478]
    assert "retrying in 2s" in log.read_text()
