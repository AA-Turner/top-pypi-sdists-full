"""an offline run's queue on disk: manifest, local-to-server id mapping, find, describe and amend it."""

from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any

from ... import errors
from ....foundation.durable.durable import file_lock, now_iso, read_plain_file, write_text_atomic
from ..journal.journal import Journal
from ....foundation.outbox_root import get_shared_outbox_root
from ..journal.paths import default_root  # noqa: F401 -- the front door's name for it
from ..journal.row_log.row_log import count_unlanded_rows
from ..journal.spill.spill import count_spilled

OFFLINE_DIRNAME = "offline"
MAPPING_NAME = "local_runs.json"
#: `on_conflict` values an offline run can honour at sync.
_OFFLINE_CONFLICT = ("error", "supersede")


# -- syncing ------------------------------------------------------------------
def read_manifest(directory: str | os.PathLike) -> dict | None:
    try:
        data = json.loads((Path(directory) / MANIFEST_NAME).read_text())
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("schema") == MANIFEST_SCHEMA else None


def read_mapping(directory: str | os.PathLike) -> dict:
    try:
        data = json.loads(read_plain_file(Path(directory) / MAPPING_NAME))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def read_local_run(queue_dir: str | os.PathLike, outbox_root: str | os.PathLike, key: str, *,
                   own_run: str | None = None) -> dict | None:
    """What this machine knows of the deferred run `local:<key>` the queue at ``queue_dir`` holds writes of, without
    asking Probe: the queue's own mapping entry; with ``own_run`` (a run token's run), only an entry for that run,
    falling back to the one recorded beside the outbox's credential queues. None, or an entry with no ``id``, when
    nothing here says (the drain then asks the server: `create_run.bind_local_refs`)."""
    from probe.sdk.routes import is_foreign_run
    from ..journal.paths import credential_queue_dirs

    entry = read_mapping(queue_dir).get(key)
    if own_run and entry and entry.get("id") and is_foreign_run(own_run, entry["id"]):
        entry = None  # root's id for another launch's run (a login drain wrote it): those writes wait for its holder
    if (not entry or not entry.get("id")) and own_run and read_manifest(queue_dir) is None:
        # A Ray worker's (E9): `take_run_token` recorded the id beside its token's queue, never root's (that
        # would re-bind tokenless workers' handles, #6859 R5-M3); the creation-key route 404s a run token. Only
        # this token's own run: another launch's id is refused as a foreign run and dead-lettered (R6-H1), so
        # that launch's writes wait in root for its own token holder.
        entry = next((found for queue in credential_queue_dirs(Path(outbox_root))
                      if (found := read_mapping(queue).get(key)) and found.get("id")
                      and not is_foreign_run(own_run, found["id"])),
                     None)
    return entry


def _write_mapping(directory: Path, key: str, run_id: str, **extra: Any) -> None:
    """Atomic: a crash leaves the old mapping or the new one, never half. Under the queue's lock: the outbox root's
    mapping is shared by every deferred run and every lookup (T9.8), and a lost entry is a run nobody beats."""
    update_mapping(directory, key, {"id": str(run_id), "synced_at": now_iso(), **extra}, should_replace=True)


def update_mapping(directory: str | os.PathLike, key: str, fields: dict, *, should_replace: bool = False) -> None:
    """Merge ``fields`` into the mapping's ``key`` entry (``should_replace``: the entry becomes ``fields``), as
    `_write_mapping` writes: atomic, under the queue's lock. A queued project or experiment create keeps its
    entry here too, under `op:<op id>` (outbox T9.13, `ops/awaited.py`)."""
    directory = Path(directory)
    with file_lock(directory / MANIFEST_LOCK_NAME):
        mapping = read_mapping(directory)
        entry = mapping.get(key) if isinstance(mapping.get(key), dict) and not should_replace else {}
        mapping[key] = {**entry, **fields}
        write_text_atomic(directory / MAPPING_NAME, json.dumps(mapping, indent=2) + "\n", mode=0o600)


def search_places(root: str | os.PathLike | None = None) -> list[Path]:
    """Where :func:`find_offline_dirs` looks under ``root``, for messages."""
    base = Path(root).expanduser() if root is not None else get_shared_outbox_root()
    return [base / OFFLINE_DIRNAME, base / "rank-*" / OFFLINE_DIRNAME, base]


def find_offline_dirs(root: str | os.PathLike | None = None) -> list[Path]:
    """Offline run directories under ``root``: one run's dir, a folder of them, or an outbox
    (its ``offline/`` and every rank's ``rank-*/offline/``: a torchrun/SLURM rank's own
    outbox, or a queue recorded by an SDK that put offline runs there). Default: this
    machine's outbox root."""
    base = Path(root).expanduser() if root is not None else get_shared_outbox_root()
    if read_manifest(base) is not None:
        return [base]
    parents = [base / OFFLINE_DIRNAME, *sorted(base.glob(f"rank-*/{OFFLINE_DIRNAME}")), base]
    found: list[Path] = []
    for parent in parents:
        if not parent.is_dir():
            continue
        for child in sorted(parent.iterdir()):
            if child.is_dir() and child not in found and read_manifest(child) is not None:
                found.append(child)
    return found


def describe(directory: Path) -> dict:
    """One offline run's state, for `probe sync --list` (no network)."""
    manifest = read_manifest(directory) or {}
    journal = Journal(directory)
    # A write a busy lock spilled is not in the queue yet, and not delivered either (Codex on #6809).
    # The rows first: they move into `ops/`.
    pending = count_unlanded_rows(directory) + len(journal.pending()) + len(journal.waiting()) + count_spilled(directory)
    failed = len(journal.failed())
    # An entry with no id (a create a person discarded, `ops/awaited.set_aside_waiters`) made no run.
    mapped = (read_mapping(directory).get(str(manifest.get("creation_key"))) or {}).get("id")
    state = "synced" if mapped and not pending and not failed else "unsynced"
    if mapped and (pending or failed):
        state = "partial"
    return {
        "key": manifest.get("creation_key"),
        "dir": str(directory),
        "state": state,
        "run_id": mapped,
        "name": manifest.get("name"),
        "project": manifest.get("project"),
        "experiment": manifest.get("experiment"),
        "recorded_at": manifest.get("recorded_at"),
        "customer_id": manifest.get("customer_id"),
        "pending": pending,
        "failed": failed,
        # Writes refused while recording (disk floor): not in the queue, so no
        # sync delivers them (`OfflineRun.finish`).
        "dropped_writes": int(manifest.get("dropped_writes") or 0),
    }


def _create_ops(journal: Journal) -> list[tuple[Path, dict]]:
    return [
        (p, op)
        for p, op in [*journal.pending(), *journal.failed()]
        if op.get("kind") in CREATE_KINDS
    ]


def amend(
    directory: Path,
    *,
    project: str | None = None,
    experiment: str | None = None,
    on_conflict: str | None = None,
    only_refused: bool = False,
) -> int:
    """`probe sync --project/--experiment/--on-conflict`: change how a still undelivered
    create is filed (somewhere that exists, or as a retry -- ``supersede`` -- of the run
    holding its ``external_id``) and put a refused one back in the queue. ``only_refused``:
    leave a create not refused alone (the flags fix what failed, not every run a folder scan
    found). Returns how many create ops changed.

    A create the fallback kept a SENT request for is re-filed too: the offline create goes to
    the new home, and the kept request is still replayed as sent (original home) if the
    server says its key already made a run."""
    if on_conflict is not None and on_conflict not in _OFFLINE_CONFLICT:
        raise errors.ValidationError(
            f"--on-conflict {on_conflict!r}: an offline run can only be delivered with "
            f"{' or '.join(_OFFLINE_CONFLICT)}"
        )
    journal = Journal(directory)
    changed = 0
    # Read, rewritten and requeued under the append lock, which every mover of failed/ holds (the service's look
    # rewrites a letter in place there, `auto_retries._stamp_first_refusals`): no rewrite is lost to another's.
    with file_lock(journal.append_lock):
        for path, op in _create_ops(journal):
            refused = path.parent == journal.failed_dir
            if only_refused and not refused:
                continue
            create = op.get("create") or {}
            if project is not None:
                create.pop("path", None)  # re-resolved from the slugs at sync
                create["project"] = project
                _drop_session_home(create)
                if experiment is None:
                    create.pop("experiment", None)
                    create.pop("question", None)
                    create.pop("experiment_name", None)
                    (create.get("body") or {}).pop("group_id", None)
            if experiment is not None:
                create.pop("path", None)
                create["experiment"] = experiment
            if on_conflict is not None:
                create["on_conflict"] = on_conflict
            op["create"] = create
            op["attempts"] = 0
            op["last_error"] = None
            # A person changed what it asks for: an old refusal says nothing of this one, so its 7 days restart, a
            # queued one's too (a slug lookup may have requeued it keeping them, `KEEPS_FIRST_REFUSAL_KEY`).
            op.pop(FIRST_REFUSED_KEY, None)
            op.pop(KEEPS_FIRST_REFUSAL_KEY, None)
            write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
            if refused:
                journal._retry_failed_locked(op.get("op_id"), run_ref=None, waits_for_run=None, should_restart_clock=True)
            changed += 1
    return changed


def _drop_session_home(create: dict) -> None:
    """A project named at `probe sync --project` is the person's own (an explicit home, never recorded in metadata):
    a chat's project `probe session project set` fixed in before (`waiting_creates.fix_session_home`) leaves no trace."""
    from ...client import HOME_MARK_KEYS

    body = create.get("body")
    metadata = body.get("metadata") if isinstance(body, dict) else None
    if isinstance(metadata, dict):
        body["metadata"] = {key: value for key, value in metadata.items() if key not in HOME_MARK_KEYS}


def bind_offline_waiting_runs(session_id: str) -> list[dict]:
    """Fix the chat's project, if one is set now, into each of its offline waiting runs' queued creates
    (`bind_waiting_create`) and take each bound one off the chat's waiting list: it waits for `probe sync` now, not
    for the chat. `probe session project set` calls it, and the producer after listing a new one (a project set between
    its queued create and its listing). The entries it bound. Never raises."""
    from ... import session_marker

    bound: list[dict] = []
    try:
        record = session_marker.read_run_home(session_id)
        if record is None:
            return bound
        for entry in session_marker.read_waiting_runs(session_id):
            if entry.get("offline") and bind_waiting_create(
                    entry["queue"], entry["op"], record, is_same_account=_is_recorded_for(entry["queue"], record)):
                bound.append(entry)
                session_marker.remove_waiting_run(session_id, entry["ref"])
    except Exception:  # noqa: BLE001 -- `probe sync` binds it at delivery instead
        pass
    return bound


#: How long `bind_waiting_create` waits for a `probe sync` holding the queue's drain lock before leaving the run to it.
BIND_LOCK_WAIT_S = 2.0


def _is_recorded_for(directory: str | os.PathLike, record: dict) -> bool:
    """Was the offline run in ``directory`` recorded for the server and team (its manifest) of a chat's project ``record``?"""
    from ...settings.hosted import is_same_service

    manifest, team = read_manifest(directory) or {}, record.get("customer_id")
    return bool(manifest.get("base_url")) and is_same_service(record["base_url"], manifest["base_url"]) and (
        not team or manifest.get("customer_id") in (None, team))


def bind_waiting_create(directory: str | os.PathLike, op_name: str, record: dict, *, is_same_account: bool = True) -> bool:
    """`probe session project set` for a run waiting for its chat's project (daemon-files-runs B4, D19): the project
    ``record`` is fixed into its queued create (``op_name`` in ``ops/``), written and fsynced, and nothing is sent:
    `probe sync` sends an offline run's there later, a drain an online run's (`set --session`, which names no record
    for two accounts' runs). Only a project of the account the run was recorded with: for another one the create only
    notes that it was tried (`HOME_TRIED_KEY`, as the drain notes it). Only a create no project is fixed in yet.
    Under the queue's drain lock (waiting up to BIND_LOCK_WAIT_S for a drain or `probe sync`) and the append lock
    `amend` rewrites under; the run's own writer only appends and never rewrites its create, and a drain reads a
    changed create again once it has the lock back. True when bound; never raises."""
    from ... import session_marker
    from ..ops.waiting_creates import fix_session_home
    from ..ops.ops import HOME_OF_SESSION_KEY, WAITING_CREATE_KIND

    try:
        journal = Journal(directory)
        path = journal.ops_dir / os.path.basename(op_name)
        # A `probe sync` holding the drain lock past BIND_LOCK_WAIT_S raises `AppendLockBusy`: it sends the run and
        # binds it itself.
        with file_lock(journal.drain_lock, timeout=BIND_LOCK_WAIT_S), file_lock(journal.append_lock):
            op = json.loads(path.read_text())
            create = op.get("create") if isinstance(op, dict) else None
            if op.get("kind") != WAITING_CREATE_KIND or not isinstance(create, dict) or create.get("project") \
                    or not create.get(HOME_OF_SESSION_KEY):
                return False
            if is_same_account:
                fix_session_home(op, record, path)
            else:
                op[session_marker.HOME_TRIED_KEY] = session_marker.get_session_home_mark(record)
                write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
            return is_same_account
    except Exception:  # noqa: BLE001 -- `probe sync` binds it at delivery instead
        return False


from probe.sdk.delivery.offline.offline import CREATE_KINDS, MANIFEST_LOCK_NAME, MANIFEST_NAME, MANIFEST_SCHEMA  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.auto_retries import FIRST_REFUSED_KEY, KEEPS_FIRST_REFUSAL_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
