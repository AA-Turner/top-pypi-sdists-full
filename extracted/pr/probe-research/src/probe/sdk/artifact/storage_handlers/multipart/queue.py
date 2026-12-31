"""The multipart op and its own queue: build, enqueue, list pending or still uploading."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any
from ...anchors import Anchor
from .....foundation.durable.durable import file_lock, write_text_atomic

#: The outbox op kind (registered in `journal.OP_KINDS`).
KIND = "multipart_upload"


def ops_dir(journal: Any) -> Path:
    """This kind's own queue: read by this release's drain, nothing older."""
    return Path(journal.dir) / "multipart" / "ops"


def failed_dir(journal: Any) -> Path:
    return Path(journal.dir) / "multipart" / "failed"


def build_op(
    journal: Any,
    *,
    run_id: str | None = None,
    name: str,
    src: str,
    kind: str | None,
    content_type: str | None,
    meta: dict | None,
    timeline_event_id: str | None,
    step_index: int | None,
    allow_copy: bool = True,
    anchor: str = Anchor.RUN.value,
    anchor_id: str | None = None,
    coords: dict | None = None,
    labels: dict | None = None,
    op_id: str | None = None,
    can_link: bool = True,
    staged_name: str | None = None,
) -> dict:
    """The queued op, staged. Its ``upload`` block has the shape readers of an upload
    op know (dead-letter reference row, output capture dedupe, `probe outbox
    status`); ``multipart`` is its own state.

    A run's op names ``run_id``; any other anchor passes ``anchor`` and
    ``anchor_id`` (None for Shared) and rides no run's lane (``run_ref`` None; every
    op here has its own lane). ``kind``/``meta``/``timeline_event_id``/``step_index``/``coords``/``labels`` are run-only,
    but for a ``meta`` of `kept` alone (sent as `kept_rules`).
    ``op_id``: an op it stands in for (a renamed dead letter); ``can_link``, ``staged_name``: as `stage`."""
    from probe.sdk.artifact.storage_handlers.multipart.staging import stage  # call time: staging imports this module

    anchor = Anchor(anchor).value
    if anchor == Anchor.RUN.value:
        anchor_id = run_id
    if anchor != Anchor.SHARED.value and not anchor_id:
        raise ValueError(f"a {anchor} upload needs its {anchor}'s id")
    run_ref = anchor_id if anchor == Anchor.RUN.value else None
    op = journal._base_op(KIND, run_ref) if op_id is None else journal._base_op(KIND, run_ref, op_id=op_id)
    op["blocking"] = False
    op["lane"] = f"multipart:{op['op_id']}"
    op["multipart"] = {
        **stage(journal, src, op["op_id"], allow_copy=allow_copy, can_link=can_link, staged_name=staged_name),
        "upload_id": None,
        "artifact_id": None,
        "part_size": None,
        "part_count": None,
        "state": "staged",
    }
    op["upload"] = {
        "anchor": anchor,
        "anchor_id": anchor_id,
        "name": name,
        "src_path": os.path.abspath(src),
        # Not in the blob store: `journal.gc_blobs` must leave it.
        "staged": False,
        "blob": None,
        "size_bytes": op["multipart"]["identity"]["size"],
        "content_type": content_type,
        "kind": kind,
        "meta": meta,
        "timeline_event_id": timeline_event_id,
        "step_index": step_index,
        # The run file's coordinate (#35): on the create, and on the pointer row if it never lands.
        **({"coords": coords} if coords else {}),
        **({"labels": labels} if labels else {}),
    }
    return op


def enqueue(journal: Any, op: dict) -> Path:
    """Queue the op in this kind's own queue (`ops_dir`). Returns its path. Raises `errors.UnsendableName` for a
    name Probe refuses (T2): the caller releases the staged copy, as for any refusal here."""
    from ....delivery import outbox as outbox_worker
    from probe.sdk.delivery.journal.artifact_names.artifact_names import refuse_unsendable_name

    refuse_unsendable_name(op)
    producer_id = getattr(journal, "_producer_id", None)
    if producer_id and not op.get("queued_by"):
        op["queued_by"] = producer_id  # whose it is (written outside `_append`): a home copy's owner (Devin on #7334)
    from probe.sdk.artifact.storage_handlers.multipart.staging import _private  # call time: staging imports this module

    path = _private(ops_dir(journal)) / f"{time.time_ns():020d}-{op['op_id']}.json"
    keeper = getattr(journal, "key_keeper", None)
    if keeper is None:
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
    else:
        # A credential queue's key stays on disk while this upload waits (D6.2): kept and queued under the append
        # lock its delete checks under, so the two never cross.
        with file_lock(journal.append_lock):
            keeper()
            write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
    try:
        # An older worker never sees this op; this lets a current one take over sooner.
        outbox_worker.ready_for(KIND, str(journal.dir))
    except Exception:  # noqa: BLE001 -- a nudge, never a condition
        pass
    return path


def pending(journal: Any) -> list[tuple[Path, dict]]:
    """The queued multipart ops, oldest first (the drain's work list)."""
    directory = ops_dir(journal)
    try:
        names = sorted(n for n in os.listdir(directory) if n.endswith(".json"))
    except OSError:
        return []
    out: list[tuple[Path, dict]] = []
    for name in names:
        path = directory / name
        try:
            op = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(op, dict) and op.get("kind") == KIND:
            out.append((path, op))
    return out


def list_letters(journal: Any) -> list[tuple[Path, dict]]:
    """This kind's dead letters in ``multipart/failed/``, oldest first."""
    out: list[tuple[Path, dict]] = []
    try:
        names = sorted(n for n in os.listdir(failed_dir(journal)) if n.endswith(".json"))
    except OSError:
        return out
    for name in names:
        path = failed_dir(journal) / name
        try:
            op = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(op, dict) and op.get("kind") == KIND:
            out.append((path, op))
    return out


def is_resent_when_its_run_lands(op: dict) -> bool:
    """A big-file dead letter still sent by itself: set aside with its deferred run's refused create, its staged copy
    kept, and requeued when that run lands (`Journal._move_back_uploads_waiting_for`). Not one whose run was discarded
    (no create will come). Any other multipart letter kept no bytes: nothing sends it."""
    from probe.sdk.delivery.ops.ops import CREATE_DISCARDED_KEY, WAITS_FOR_RUN_KEY  # call time, as below

    return bool(op.get(WAITS_FOR_RUN_KEY)) and not op.get(CREATE_DISCARDED_KEY)


def list_letters_waiting_for_run(journal: Any) -> list[tuple[Path, dict]]:
    """This kind's dead letters set aside with a deferred run whose create was refused (`waits_for_run`): their
    staged copy is kept until 7 days after staging (`staging.gc_staging`), and the run's landing requeues them
    (#6897 R2). A discarded run's are not set aside here: their copy goes when they are dead-lettered."""
    from probe.sdk.delivery.ops.ops import WAITS_FOR_RUN_KEY  # call time: the delivery package imports this one

    return [(path, op) for path, op in list_letters(journal) if op.get(WAITS_FOR_RUN_KEY)]


def _live_op_ids(journal: Any) -> set[str]:
    """Op ids still queued, or set aside in ``multipart/held/`` (their staged copy is kept, R9)."""
    names: list[str] = []
    for folder in (ops_dir(journal), ops_dir(journal).parent / "held"):
        try:
            names.extend(os.listdir(folder))
        except OSError:
            continue
    return {n[: -len(".json")].rsplit("-", 1)[-1] for n in names if n.endswith(".json")}


def still_uploading(journal: Any, op_ids: list[str]) -> list[str]:
    """Which of these multipart ops are still queued."""
    if not op_ids:
        return []
    live = _live_op_ids(journal)
    return [op_id for op_id in op_ids if op_id in live]


def find_newer_version(journal: Any, op: dict) -> str | None:
    """The op id of a multipart op queued after ``op`` for the same file (same server, credential, anchor, name and
    path), in ``multipart/ops/`` or ``multipart/held/`` of any queue of this outbox; None when there is none (E5)."""
    versions = _list_versions(journal, op)
    own = next((at for at, op_id, _ in versions if op_id == op.get("op_id")), None)
    if own is None:
        return None
    return next((op_id for at, op_id, _ in versions if at > own), None)


def get_replace_warning(journal: Any, op: dict) -> str | None:
    """The warning for a log that queues ``op`` while an older queued version of the same file shares a hardlink whose
    bytes changed: that older version is skipped (newest wins). None when nothing is (E8)."""
    from probe.sdk.artifact.storage_handlers.multipart.staging import get_staged_identity

    versions = _list_versions(journal, op)
    own = next((at for at, op_id, _ in versions if op_id == op.get("op_id")), None)
    for at, _op_id, older in versions:
        state = older.get("multipart") or {}
        if own is not None and at < own and state.get("stage_mode") == "hardlink" and (
                get_staged_identity(state) != state.get("identity")):
            name = (op.get("upload") or {}).get("name")
            return (f"probe: an older queued version of {name!r} is skipped: the file changed before it was sent. "
                    "Save to a new name each time to keep every version.")
    return None


def _list_versions(journal: Any, op: dict) -> list[tuple[str, str, dict]]:
    """``(queue time, op id, op)`` of every live multipart op of ``op``'s file in this outbox, oldest first."""
    from probe.sdk.delivery.journal.paths import credential_queue_dirs
    from probe.sdk.delivery.offline.queue import read_mapping
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE

    queue = Path(journal.dir)
    root = queue.parent.parent if queue.parent.name == CREDENTIAL_NAMESPACE else queue
    mapping = {**read_mapping(root), **read_mapping(queue)}
    wanted = _get_version_key(op, mapping)
    found: list[tuple[str, str, dict]] = []
    for directory in (root, *credential_queue_dirs(root)):
        for folder in (directory / "multipart" / "ops", directory / "multipart" / "held"):
            try:
                names = [n for n in os.listdir(folder) if n.endswith(".json")]
            except OSError:
                continue
            for name in names:
                try:
                    other = json.loads((folder / name).read_text())
                except (OSError, ValueError):
                    continue
                if isinstance(other, dict) and other.get("kind") == KIND and _get_version_key(other, mapping) == wanted:
                    at, _, op_id = name[: -len(".json")].partition("-")
                    found.append((at, op_id, other))
    return sorted(found, key=lambda item: item[:2])


def _get_version_key(op: dict, mapping: dict) -> tuple:
    """What makes two ops versions of one file. A deferred run's ``local:<key>`` reads as the id its create landed
    with: the drain rewrites only the op it sends (`create_run`)."""
    from probe.sdk.delivery.offline.offline import LOCAL_PREFIX

    context = op.get("context") if isinstance(op.get("context"), dict) else {}
    principal = context.get("principal") if isinstance(context.get("principal"), dict) else {}
    upload = op.get("upload") if isinstance(op.get("upload"), dict) else {}
    anchor_id = upload.get("anchor_id")
    if isinstance(anchor_id, str) and anchor_id.startswith(LOCAL_PREFIX):
        anchor_id = (mapping.get(anchor_id[len(LOCAL_PREFIX):]) or {}).get("id") or anchor_id
    return (context.get("base_url"), principal.get("fingerprint"), upload.get("anchor"), anchor_id,
            upload.get("name"), upload.get("src_path"))
