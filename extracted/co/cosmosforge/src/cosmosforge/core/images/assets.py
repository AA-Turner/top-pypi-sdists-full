"""Share runtime build inputs across runs, including cross-filesystem sources."""
import errno
import fcntl
import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

from cosmosforge import config


def link_asset(source, target):
    source = Path(source).resolve()
    try:
        os.link(source, target)
        return
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
    # The server's run storage and shared cache live on the data filesystem.
    # Local CLI builds outside that filesystem still use a temporary copy.
    if not config.SERVER_ROOT.exists() or config.SERVER_ROOT.stat().st_dev != target.parent.stat().st_dev:
        shutil.copy2(source, target)
        return
    info = source.stat()
    key = f'{info.st_dev}-{info.st_ino}-{info.st_size}-{info.st_mtime_ns}'
    cache = config.SERVER_ROOT / 'runtime-assets'
    cache.mkdir(exist_ok=True)
    cached = cache / key
    with (cache / (key + '.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not cached.exists():
            with tempfile.NamedTemporaryFile(dir=cache, prefix='.asset-', delete=False) as stream:
                temporary = Path(stream.name)
            try:
                shutil.copy2(source, temporary)
                with temporary.open('rb') as stream:
                    os.fsync(stream.fileno())
                temporary.replace(cached)
            finally:
                temporary.unlink(missing_ok=True)
        os.link(cached, target)


@contextmanager
def overlay_assets(extra, assets):
    """Release build-input links on both success and failure; retain logs."""
    staged = []
    try:
        for source, name in assets:
            target = extra / name
            target.unlink(missing_ok=True)
            staged.append(target)
            link_asset(source, target)
        yield
    finally:
        for target in staged:
            target.unlink(missing_ok=True)
