"""The outbox roots a machine service drains besides the default one: each job's own service's (Q1) and the ones
processes noted (a job's own $TMPDIR, D12). Stdlib only: the service reads them without the SDK's client door."""

from __future__ import annotations

import os
from pathlib import Path

from probe.foundation.service_api.paths import OWN_FALLBACK_ROOT_NAME

from .outbox_root import JOB_OUTBOX_NAME

#: An SDK's own state root beside an older machine service (C1, the D13 pattern): under the
#: state dir, else (a read-only home) under the outbox root as `OWN_FALLBACK_ROOT_NAME`.
OWN_ROOT_NAME = "sdk-service"
#: `<service dir>/outbox-roots/`: one file per outbox root a process on this machine queued in off the home (D12),
#: so the machine's service finds one in a temp dir only that process named (a job's own `$TMPDIR`).
RECORDED_ROOTS_DIRNAME = "outbox-roots"
_recorded: set = set()


def record_outbox_root(root) -> None:
    """Note ``root`` for this machine's service (`get_recorded_outbox_roots`), once per process. Never raises."""
    import hashlib

    from probe.foundation.durable.durable import write_text_atomic
    from probe.foundation.service_api import paths

    key = str(root)
    if key in _recorded:
        return
    _recorded.add(key)
    try:
        folder = paths.service_dir() / RECORDED_ROOTS_DIRNAME
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_text_atomic(folder / hashlib.sha256(key.encode()).hexdigest()[:16], key + "\n", mode=0o600)
    except Exception:  # noqa: BLE001 -- a note for the service's sweep, never a failed write
        pass


def get_recorded_outbox_roots() -> list:
    """The outbox roots processes on this machine noted (`record_outbox_root`) that are still there; the note of
    one gone (a job's temp dir, removed with the job) is dropped."""
    from probe.foundation.service_api import paths

    found = []
    try:
        notes = sorted((paths.service_dir() / RECORDED_ROOTS_DIRNAME).iterdir())
    except OSError:
        return found
    for note in notes:
        try:
            root = Path(note.read_text(errors="replace").strip())
            if not root.is_absolute():
                continue
            if os.path.lexists(root):
                found.append(root)
            else:
                note.unlink()
        except OSError:
            continue
    return found


def get_job_outbox_roots(fallback_roots) -> list:
    """Every outbox of a service of a process's own here (Q1, `set_job_outbox_root`): in each own root under
    the state dir and under each of ``fallback_roots`` (`get_own_root`), so the machine's service drains a job's
    queue once that job and its service are gone (D12)."""
    from probe.foundation.service_api import paths

    found = []
    for parent in (paths.state_dir() / OWN_ROOT_NAME, *(Path(root) / OWN_FALLBACK_ROOT_NAME for root in fallback_roots)):
        try:
            jobs = sorted(child for child in parent.iterdir() if child.name != JOB_OUTBOX_NAME and child.is_dir()
                          and not child.is_symlink())
        except OSError:
            continue
        found += [own / JOB_OUTBOX_NAME for own in (parent, *jobs) if (own / JOB_OUTBOX_NAME).is_dir()]
    return found
