"""The run's execution-record route (`POST /v1/runs/{run}/execution-record`, T9.11), and the old way to a server
without it (POST the record, then PATCH the run's env_ref to its hash): asked live, and taken at the drain."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from probe.generated.api_paths import EXECUTION_RECORDS

from ... import routes
from ...artifact.kinds import ArtifactKind

#: What `/v1/server/features` declares on a server with the route (review of #6875, B1).
FEATURE = "run_execution_record"
#: The record's own door on every server: content-addressed, names no run.
OLD_RECORD_PATH = EXECUTION_RECORDS
#: Above this many queued ops, the run's lane is not scanned: delivery is behind, so the record queues (D2).
_MAX_SCANNED_OPS = 1000


def ask_record_route(client: Any) -> bool | None:
    """Whether the server takes the route, as `/v1/server/features` says (cached by the client); None when it
    could not be asked (Probe did not answer). A client that cannot ask (a test double) is taken to have it."""
    supports = getattr(client, "supports_feature", None)
    if not callable(supports):
        return True
    try:
        return bool(supports(FEATURE))
    except Exception:  # noqa: BLE001 -- not asked is not "no": the write queues, and the drain decides
        return None


def send_record_old_way(client: Any, body: dict) -> dict | None:
    """The record POSTed now to a server without the route, as before T9.11; the caller PATCHes env_ref to its
    `content_hash`. Raises what the send raised."""
    return client.transport.post(OLD_RECORD_PATH, _to_old_body(body))


def has_queued_record(client: Any, run_id: str, *, should_scan_any_size: bool = False) -> bool:
    """Whether an older code record of this run waits in the queues this client's `flush()` drains (D2): one sent
    around it would land first, and the older one then put the run's env_ref back (S1). A run-token child's own
    queue only: it cannot drain the root's, so a strict send would raise on it (review of #6875 fix round 2, L2).
    Across queues the server's newer-wins rule orders stamped records only: an unstamped record (CLIs v0.824.0 to
    v0.827.0 queued them) or an old-way PATCH still lands by arrival (review of #6939 L1). Only what sets env_ref
    counts: a record that is not the hardware fallback, or an old-way PATCH naming `env_ref`. Metrics and logs never
    do, so a run that is logging still sends its snapshot now (fix round 1 review, 1). Above `_MAX_SCANNED_OPS`
    queued ops the lane is not scanned and the answer is yes, unless ``should_scan_any_size``: a strict send, before
    and after its drain, whose yes costs a drain, so it looks instead. That look parses every queued op of the
    queues (op file names hold no run), about 0.8 s at 20,000 ops, on each strict call: never cached, as the queues
    change between calls (review of #6939 L3)."""
    journal = getattr(client, "journal", None)
    if journal is None:
        return False
    try:
        from ...delivery.journal.journal import Journal
        from ...delivery.journal.run_ops import RunOps
        from ...delivery.status_fields import StatusField

        status = Journal.read_status(journal.dir, include_receipts=False, should_follow_pause=False) or {}
        if not should_scan_any_size and int(status.get(StatusField.PENDING) or 0) > _MAX_SCANNED_OPS:
            return True
        ops = RunOps(journal, run_id, blocking_only=False, queues=journal.namespaces()).pending()
        return any(_can_set_env_ref(path) for path in ops)
    except Exception:  # noqa: BLE001 -- cannot read the outbox: sent now, as before D2, so the record still lands
        return False


def _can_set_env_ref(op_path: Any) -> bool:
    """Whether the queued op at ``op_path`` can set the run's env_ref when it lands."""
    try:
        op = json.loads(op_path.read_text())
    except (OSError, ValueError):
        return False  # delivered since the listing, or corrupt (quarantine's business)
    body = op.get("body") if isinstance(op, dict) else None
    if not isinstance(body, dict):
        return False
    kind = routes.classify(op.get("method") or "", op.get("path")).op
    if kind is routes.WriteOp.EXECUTION_RECORD:
        return not body.get("is_fallback")
    return kind is routes.WriteOp.RUN_PATCH and "env_ref" in body


def build_code_lane(run_id: str, snapshot_id: str) -> str:
    """The lane one snapshot's diffs and then its row ride, apart from the run's own: the row waits for its own diffs
    alone (`outbox/held`)."""
    return f"{_get_code_lanes(run_id)}:{snapshot_id}"


def _get_code_lanes(run_id: str) -> str:
    """What the lane of each snapshot of the run starts with; an older release's lane was this alone."""
    return f"code-diff:{run_id}"


def has_queued_code(
    client: Any, run_id: str, *, snapshot_id: str | None = None, should_count_held: bool = True
) -> bool:
    """Whether a diff or a code-snapshot row of this run (of ``snapshot_id``: of that snapshot) still waits in the
    outbox. ``should_count_held`` False: not one set aside after a failure, which no flush sends."""
    from ...delivery.outbox.held import held_lanes

    wanted = _get_code_lanes(run_id) if snapshot_id is None else build_code_lane(run_id, snapshot_id)
    return any(
        should_count_held or op["lane"] not in held_lanes(op_path.parent.parent)
        for op_path, op in _read_code_ops(client, run_id, wanted)
    )


def load_queued_row_meta(client: Any, run_id: str, snapshot_id: str) -> dict[str, Any] | None:
    """The `meta` of this snapshot's row as it waits in the outbox, the newest when it was written again; None when it
    does not."""
    if getattr(client, "journal", None) is None:
        return None
    bodies = [op.get("body") or {} for _, op in _read_code_ops(client, run_id, build_code_lane(run_id, snapshot_id))]
    metas = [body["meta"] for body in bodies if body.get("kind") == ArtifactKind.CODE_SNAPSHOT and body.get("meta")]
    return metas[-1] if metas else None


def _read_code_ops(client: Any, run_id: str, wanted: str) -> Iterator[tuple[Path, dict[str, Any]]]:
    """The run's waiting ops in the lane ``wanted``, or in one below it, oldest first in each queue."""
    from ...delivery.journal.run_ops import RunOps

    journal = client.journal
    for op_path in RunOps(journal, run_id, blocking_only=False, queues=journal.namespaces()).pending():
        try:
            op = json.loads(op_path.read_text())
        except (OSError, ValueError):
            continue  # delivered since the listing
        if f"{op.get('lane')}:".startswith(f"{wanted}:"):
            yield op_path, op


def deliver_record_old_way(client: Any, path: str, body: dict) -> dict | None:
    """The drain's way for a queued record that met a server without the route (a route-absent 404, B1): the two
    writes of before T9.11, so the record lands rather than being dead-lettered. A fallback record (the hardware
    inventory) sets env_ref only on a run that has none, read first as the hardware rail did."""
    record = send_record_old_way(client, body)
    content_hash = (record or {}).get("content_hash")
    run_ref = routes.run_ref_of(path)
    if not content_hash or run_ref is None:
        return record
    run_path = routes.path_for(routes.WriteOp.RUN_PATCH, run_ref)
    if body.get("is_fallback") and (client.transport.get(run_path) or {}).get("env_ref"):
        return record
    client.transport.patch(run_path, {"env_ref": content_hash})
    return record


def _to_old_body(body: dict) -> dict:
    return {key: value for key, value in body.items() if key not in ("is_fallback", "sections", "writer")}
