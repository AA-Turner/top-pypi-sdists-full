"""The cloud preemption notice watcher (front door). `start_preempt_notice_watcher(run)` when a process-bound run
handle is built (`Client._wrap_run`): if this machine is a GCP, AWS or Azure VM, the cloud's notice that it
will be reclaimed is recorded on the run before the machine goes. Off with ``PROBE_PREEMPT_NOTICE=0``. Design: DESIGN.md."""

from __future__ import annotations

import os
import threading
from typing import Any

from .cloud_notice import CloudName, CloudNotice, PreemptNotice, pick_cloud_notice
from .preempt_notice import ENV, PreemptNoticeWatcher, SendOutcome, is_enabled

_watcher: PreemptNoticeWatcher | None = None
_watcher_lock = threading.Lock()


def start_preempt_notice_watcher(run: Any) -> None:
    """Watch for ``run`` on this process's one watcher thread; on a notice the run starts delivering its
    queued writes and the notice is recorded on it. Returns at once; never raises."""
    global _watcher
    try:
        if not is_enabled():
            return
        with _watcher_lock:
            if _watcher is None:
                _watcher = PreemptNoticeWatcher()
            watcher = _watcher
        watcher.watch(run)
    except Exception:  # noqa: BLE001 -- a run never fails to open over this
        pass


def _forget_in_child() -> None:
    """A forked child has no watcher thread: it starts its own for the runs it opens."""
    global _watcher, _watcher_lock
    _watcher = None
    _watcher_lock = threading.Lock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_forget_in_child)

__all__ = [
    "ENV",
    "CloudName",
    "CloudNotice",
    "PreemptNotice",
    "PreemptNoticeWatcher",
    "SendOutcome",
    "pick_cloud_notice",
    "start_preempt_notice_watcher",
]
