"""Helpers for JuiceFS client processes, kept apart from ``_base_volume``.

``_await_proc_exit`` lives here rather than in the Volume base so the backend
modules can use it without importing up from ``_base_volume``, which already
imports them: a cycle.
"""

from __future__ import annotations

import asyncio
import subprocess


async def _await_proc_exit(proc: subprocess.Popen, timeout: float, *, poll_interval: float = 0.05) -> bool:
    """Cooperatively wait up to ``timeout`` seconds for ``proc`` to exit.

    Polls ``proc.poll()`` between ``asyncio.sleep`` naps instead of blocking a
    worker thread on ``proc.wait(timeout)`` via ``asyncio.to_thread``. The
    blocking form is uninterruptible — if the awaiting task is cancelled the
    thread keeps waiting on the (potentially long-lived) daemon — and it ties
    up a slot on the process-wide default executor for the whole wait. This
    poll is cancellable and touches no thread pool.

    Returns ``True`` if the process exited, ``False`` on timeout. We poll a
    plain :class:`subprocess.Popen` rather than adopt it into
    ``asyncio.subprocess`` because these daemons outlive the call that spawned
    them and are shared across the syncify background loop's tasks.
    """
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while proc.poll() is None:
        if loop.time() >= deadline:
            return False
        await asyncio.sleep(poll_interval)
    return True
