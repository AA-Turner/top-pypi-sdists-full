"""Run a time-bounded registry push with optional authentication refresh."""

import os
import re
import signal
import subprocess
import tempfile
from time import monotonic

from cosmosforge.core.images.policy.recovery import transient

_AUTH_REFRESH = re.compile(
    rb'(?im)^(?:unauthorized: authentication required|'
    rb'Registry login attempt \d+/\d+: authentication_required|'
    rb'error from registry: failed to authorize: failed to fetch oauth token: '
    rb'[^\r\n]*: 401 Unauthorized)\r?$',
)
_LEGACY_LOGIN_FAILURE = '错误: docker login 失败'.encode()


_TRANSIENT_PUSH = re.compile(
    rb'Registry login attempt \d+/\d+: (?:login_timeout|transient_network_or_registry_error)|'
    rb'timeout awaiting response headers|i/o timeout|context deadline exceeded|'
    rb'too many requests|(?:500|502|503|504) (?:Internal Server Error|Bad Gateway|'
    rb'Service Unavailable|Gateway Timeout)', re.IGNORECASE,
)


class RegistryPushInterrupted(TimeoutError):
    """An interrupted push can retry after releasing its publication slot."""


def _run(command, log, *, env, timeout, lock_fd):
    # The watchdog outlives the worker and kills the whole group, including the
    # Docker client and helper pipelines. Keep the slot locked until they exit.
    with tempfile.TemporaryDirectory(prefix="cf-push-auth-") as auth, log.open("a+b") as stream:
        offset = stream.tell()
        result = subprocess.run(
            ["timeout", "--signal=KILL", f"{max(0.001, timeout):.3f}s", "env",
             f"COSMOSFORGE_PUSH_LOG={log.resolve()}", *command],
            stdout=stream, stderr=subprocess.STDOUT,
            env={**(os.environ if env is None else env), "COSMOSFORGE_PUSH_AUTH_DIR": auth},
            pass_fds=(lock_fd,) if lock_fd is not None else (), check=False,
        )
        if result.returncode == 0:
            return
        if result.returncode in (-signal.SIGKILL, 124, 137):
            raise RegistryPushInterrupted(f"Registry push exceeded {timeout:g}s; see {log}")
        stream.seek(max(offset, stream.seek(0, os.SEEK_END) - 65536))
        tail = stream.read()
        if transient(tail) or _TRANSIENT_PUSH.search(tail):
            raise RegistryPushInterrupted(f"Registry push encountered a transient error; see {log}")
    raise RuntimeError(f"Registry publication failed (exit {result.returncode}); see {log}")


def publish(helper, image, repository, log, env, *, refresh_auth=False, timeout=1200, lock_fd=None):
    deadline = monotonic() + timeout
    offset = log.stat().st_size if log.exists() else 0
    command = [helper, 'push', image, repository]
    try:
        _run(command, log, env=env, timeout=timeout, lock_fd=lock_fd)
        return
    except RuntimeError:
        if not refresh_auth:
            raise
        with log.open('rb') as stream:
            stream.seek(max(offset, log.stat().st_size - 8192))
            tail = stream.read()
        if not (_AUTH_REFRESH.search(tail) or tail.strip().splitlines()[-1:] == [_LEGACY_LOGIN_FAILURE]):
            raise
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise
    with log.open('a') as stream:
        stream.write('Refreshing registry credentials once after push authentication failure\n')
    fresh_env = {**(os.environ if env is None else env), 'COSMOSFORGE_REFRESH_REGISTRY_AUTH': '1'}
    # A second denial propagates as an error; authorization is not assumed.
    _run(command, log, env=fresh_env, timeout=remaining, lock_fd=lock_fd)
