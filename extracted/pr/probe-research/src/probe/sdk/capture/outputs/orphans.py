"""Orphans: capture windows whose job and log helper both died (one SIGKILL of the whole group, or the machine out of
memory). Nobody listed the job's files, so the box watcher, which sees the death, says so on the run and starts the
recovery (DESIGN.md, "Job and helper killed together")."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ....foundation.os_backend.os_backend import DETACHED
from .host_registry import _entries, _helper_alive, _record_alive
from .recovery import _claim_fresh, _forked_writer_alive, _say_outputs_pending


@dataclass(frozen=True)
class Orphan:
    path: Path
    record: dict[str, Any]

    def say_pending(self, client: Any) -> None:
        if self.record.get("sweeps") and not self.record.get("is_close_over"):
            _say_outputs_pending(client, str(self.record["run_id"]), self.path, self.record)

    def start_recovery(self, key: dict[str, str] | None) -> None:
        """A process of its own, with the run's own ``key`` in its environment, as the log helper's has it. It sends what
        a plan names, never a file that could be another job's; without a plan the log alone, and the run says so."""
        from ....foundation.service_api.start import build_module_argv, get_package_dir
        from ...delivery.outbox.kept_key import KEY_VARIABLES

        env = {name: value for name, value in os.environ.items() if key is None or name not in KEY_VARIABLES}
        try:
            subprocess.Popen(
                build_module_argv(sys.executable, "probe.sdk.outputs", ["--recover", str(self.path)], get_package_dir()),
                env={**env, **(key or {})}, cwd=self.path.parent,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **DETACHED,
            )  # fmt: skip
        except OSError:
            pass  # the machine's next run starts it (`_recover_stale_logs`)


def list_orphans(run_id: str) -> list[Orphan]:
    """Not a window whose helper lives (it does all this itself), nor one a process forked from the job goes on with."""
    try:
        entries = _entries()
    except OSError:
        return []
    return [
        Orphan(path, record) for path, record in entries
        if record.get("run_id") == run_id and not _record_alive(record) and not _helper_alive(record)
        and not _claim_fresh(path) and _forked_writer_alive(path) is None
    ]  # fmt: skip
