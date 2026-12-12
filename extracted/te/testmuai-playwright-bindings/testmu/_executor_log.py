"""Shared resolution of the @executor log path (spec §5.2).

One rule for everyone who writes or reads an executor log — the binding's
``execute_custom_script`` (write) and ``custom_execution_query`` (read):

    base = $KANE_EXECUTOR_LOG_DIR (if set & non-empty)  else  <system-temp>/kaneai
    path = base/executor-<id>.log

The default lives in the OS temp dir (so the OS reaps it) and is deterministic
from the ``id`` alone — no ``cwd``, no session context — so the write and the
read agree in replay and in exported standalone code, which have no session-id.
``KANE_EXECUTOR_LOG_DIR`` is an OS-overridable escape hatch (a pre-existing value
wins); the runner points it at a session-scoped temp dir.
"""
import os
import re
import tempfile


def executor_log_dir() -> str:
    override = os.environ.get("KANE_EXECUTOR_LOG_DIR")
    base = override if (override and override.strip()) else os.path.join(tempfile.gettempdir(), "kaneai")
    os.makedirs(base, exist_ok=True)
    return base


_SAFE_ID = re.compile(r"^[A-Za-z0-9_.-]+$")


def executor_log_path(exec_id: str) -> str:
    """The log for one executor id, which must be one plain file-name segment:
    a recorded or hand-edited id can never make it a path."""
    exec_id = exec_id or "exec"
    if not _SAFE_ID.match(exec_id) or exec_id in (".", ".."):
        raise ValueError(f"executor id {exec_id!r} is not a plain name")
    return os.path.join(executor_log_dir(), f"executor-{exec_id}.log")
