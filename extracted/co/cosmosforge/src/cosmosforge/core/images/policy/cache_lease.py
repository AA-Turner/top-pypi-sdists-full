"""Fence Harbor image collection against complete local execution attempts."""

import fcntl
from contextlib import contextmanager

from cosmosforge import config


def lock_path():
    directory = config.SERVER_ROOT / 'image-cache'
    directory.mkdir(parents=True, exist_ok=True)
    return directory / 'harbor-execution.lock'


@contextmanager
def execution_lease():
    # Multiple tasks can execute together. The collector takes LOCK_EX on
    # the same inode and must retain it through its last image removal.
    # Keep the descriptor private; process death releases it automatically.
    with lock_path().open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_SH)
        yield
