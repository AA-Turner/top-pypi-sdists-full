"""The outbox journal's frozen contract (plan D8): v1 is what every release since 0.24.0 wrote, and
what a Probe service's own drain reads, whatever SDK wrote it. Never changed in place: a new field
is optional, a new op kind is held by an older drain (plan 1.11), anything else is v2 beside v1.
The layout and op fields: DESIGN.md, "The v1 contract"."""

from __future__ import annotations

import re
from typing import Any

from ..ops.ops import DELIVERY_SCHEMA, HOST_BLOB_PREFIX, OP_KINDS, SCHEMA

#: The journal version this SDK writes; a service lists those it reads in `service.hello`'s
#: `outbox_journals` (`foundation/service_api/wire.OUTBOX_JOURNALS`, held equal by a test).
JOURNAL_VERSION = 1
#: Every version this release's drain reads.
READ_VERSIONS = (1,)
#: An optional v1 multipart field a pod's spill sets on an op whose staged copy changed while it was packed: the import
#: leaves that op out and says so on the run's loss report (outbox follow-ups E41).
SPILL_CHANGED_KEY = "spill_changed"
#: The `schema` of a v1 op: the queue's, and the delivery-v1 receipts' (`delivery-v1/`).
V1_SCHEMAS = frozenset({SCHEMA, DELIVERY_SCHEMA})
#: The op kinds released SDKs queued, oldest first (R8, `git log -S` on the ops module):
#: http, upload, rejected_http (0.24.0, #107); create_run (0.192.0, #2036); multipart_upload
#: (0.194.0, #2074); catalog_manifest (0.253.0, #2791).
V1_KINDS = frozenset({"http", "upload", "rejected_http", "create_run", "multipart_upload", "catalog_manifest"})

assert V1_KINDS <= OP_KINDS, "a v1 kind this drain cannot deliver"

#: A v1 queue's folders that hold writes still to send (DESIGN.md, "The v1 contract"): what a pod's spill packs
#: (T9.24), each file in them but dot-named ones (locks). `catalog/` holds a manifest op's body, `held/` writes set
#: aside after a stall, `spill/` writes a busy append lock turned away (T20). Never `discarded/` (set aside on purpose):
#: in the receipt namespace it is also the tombstone `recover_intents` reads, so the spill leaves out each intent
#: whose request has one, or the import would put the request back and send it (review of #6879 T1).
V1_QUEUE_FOLDERS = (
    "ops", "failed", "held", "blobs", "waiting", "catalog", "spill", "producers",
    "multipart/ops", "multipart/staged", "multipart/failed", "multipart/held",
    "intents", "receipts",
)
#: A v1 queue's own files a drain reads: `status.json`, the takeover marker, the receipt index, and `local_runs.json`
#: (`offline.queue.MAPPING_NAME`: each queued create's server id once it landed, which the writes bound to it need;
#: review of #6879 S1). Left out on purpose, so never packed: `paused` (a person's pause: the import would never send),
#: `discarded/` (set aside on purpose; a discarded receipt request's intent is left out with it), `deferred/` (a live
#: handle's manifest, never read by a drain), and what a drain or poller rewrites for this machine's own reports:
#: `dead_letters.json`, `ignored_points.json`, `kept_coordinates.json`, `hidden_secrets.json`, `patch_outcomes.json`,
#: `progress.json`, `team_slowed_at`, `sender_id`, `drainer.log`;
#: `correlations/` and `correlation-stripes/` (locks); `.ignored_points.json.lock` and `.kept_coordinates.json.lock`, `.hidden_secrets.json.lock`, `.patch_outcomes.json.lock`;
#: `wal/` (rows `log()` wrote, `journal/row_log`): every reader of a queue puts them in `ops/` first, and the import
#: refuses a path it does not know; every dot name but a hosted dataset's copy (`_HOST_COPY`), so
#: `.registrations.json` too (`awaited.REGISTRATIONS_INDEX_NAME`, T9.22): read only when a write is appended, to stamp a
#: use with the registrations it waits for, and the import appends nothing; each queued use already carries its
#: `read_after`, and its release finds the registration by op id in `ops/` (review of #6879 X1).
V1_QUEUE_FILES = ("status.json", "takeover-holds", "receipts-v1.sqlite3", "local_runs.json")
#: Where each file the SDK writes in `V1_QUEUE_FOLDERS` sits, below the queue: `*` is one name of its own making.
#: Every writer is here: a lane hold is `held/lanes/<lane hash>.json` (`outbox.held.hold_lane`), a busy lock's
#: writes `spill/<pid>-<token>/<file>` (`journal.spill`), everything else one file in its folder. The one table a pod's
#: spill packs by and the server's import unpacks by (T9.24, review of #6879 R1: a lane hold the server's own copy
#: missed threw away the whole spill); a test packs a queue built by the real writers and unpacks it whole.
V1_QUEUE_PATHS = (
    "ops/*", "failed/*", "held/*", "held/lanes/*", "blobs/*", "waiting/*", "catalog/*", "spill/*/*", "producers/*",
    "multipart/ops/*", "multipart/staged/*", "multipart/failed/*", "multipart/held/*", "intents/*", "receipts/*",
)
#: The receipt namespace under a queue (`ops.DELIVERY_NAMESPACE`): a v1 queue of its own, packed with it.
V1_RECEIPTS = "delivery-v1"
#: A name the journal joins to one of its own folders, as it makes them: an op id (a uuid hex, `hosted-<hash>`), a
#: queue file name (`<seq>-<ns>-<op id>.json`) or a blob (a sha256). One plain name: never `/abs`, `..` or `a/b`.
_PLAIN_NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}\Z")
#: A blob an op names (an upload's `blob`, a hosted file's): its sha256, as the journal names a staged copy.
_BLOB_NAME = re.compile(r"[0-9a-f]{64}\Z")
#: The one dot name packed: a hosted dataset's copy of a blob, `blobs/.host-<sha256>` (`ops.HOST_BLOB_PREFIX`, T9.22),
#: which a `catalog_host` op sends. Left out, the import dead-lettered the op ("the queued copy ... is gone") and the
#: version was lost (review of #6879 X1).
_HOST_COPY = re.compile(re.escape(HOST_BLOB_PREFIX) + r"[0-9a-f]{64}\Z")


def is_newer_than_v1(op: Any) -> bool:
    """An op of a journal version after v1 (a `schema` string v1 does not name): a v1 drain holds
    it in its run's order, never sends or dead-letters it. An op with no `schema` is v1's."""
    schema = op.get("schema") if isinstance(op, dict) else None
    return isinstance(schema, str) and schema not in V1_SCHEMAS


def is_plain_name(name: Any) -> bool:
    """Whether ``name`` is one plain file name: what a journal path read from an op, intent or waiting record must be
    before the journal joins it to its own folder (`Path / "/abs"` is `/abs`)."""
    return isinstance(name, str) and name not in (".", "..") and _PLAIN_NAME.match(name) is not None


def is_blob_name(name: Any) -> bool:
    """Whether ``name`` is a blob as an op names it: 64 lowercase hex (a sha256). The journal joins it to `blobs/`, as
    itself or as a hosted copy (`.host-<sha256>`)."""
    return isinstance(name, str) and _BLOB_NAME.match(name) is not None


def get_queue_parts(name: str) -> tuple[str, ...]:
    """``name`` (a `/` path below a queue) split into its parts, the receipt namespace's prefix taken off."""
    parts = tuple(part for part in name.split("/") if part)
    return parts[1:] if parts[:1] == (V1_RECEIPTS,) else parts


def _find_v1_folder(parts: tuple[str, ...]) -> str | None:
    """The v1 folder ``parts`` start in (`ops`, `multipart/ops`, ...), else None."""
    for folder in V1_QUEUE_FOLDERS:
        folder_parts = tuple(folder.split("/"))
        if parts[: len(folder_parts)] == folder_parts:
            return folder
    return None


def _matches(parts: tuple[str, ...], pattern: str) -> bool:
    wanted = pattern.split("/")
    return len(parts) == len(wanted) and all(want in ("*", part) for want, part in zip(wanted, parts))


def is_v1_file(name: str) -> bool:
    """Whether ``name`` (a `/` path below a queue) is a file of the v1 layout: a `V1_QUEUE_FILES` file, or a
    `V1_QUEUE_PATHS` path, at the queue or in its receipt namespace (`delivery-v1/`). No part dot-named (a lock), but a
    hosted dataset's copy, `blobs/.host-<sha256>` (`_HOST_COPY`)."""
    parts = get_queue_parts(name)
    if len(parts) == 2 and parts[0] == "blobs" and _HOST_COPY.match(parts[1]) is not None:
        return True
    if not parts or any(part.startswith(".") for part in parts):
        return False
    if len(parts) == 1:
        return parts[0] in V1_QUEUE_FILES
    return any(_matches(parts, pattern) for pattern in V1_QUEUE_PATHS)


def is_off_v1_layout(name: str) -> bool:
    """Whether ``name`` is in a v1 folder but at no `V1_QUEUE_PATHS` path: nothing the SDK writes, so nothing a pod
    packs. A name with a dot-named part (a lock) is not: it is never packed or written, whatever its depth."""
    parts = get_queue_parts(name)
    if len(parts) < 2 or _find_v1_folder(parts) is None or any(part.startswith(".") for part in parts):
        return False
    return not any(_matches(parts, pattern) for pattern in V1_QUEUE_PATHS)


def has_plain_names(op: Any) -> bool:
    """Whether every name ``op`` gives a journal path is one plain name: its `op_id`, `queue_filename` and upload
    `blob`, each when present. An op that fails names a file outside its queue: a corrupted journal, or a pod's spill
    built to write or read past the spill (T9.24, review of #6879 N1). It is refused, never joined."""
    if not isinstance(op, dict):
        return False
    upload = op.get("upload")
    blob = upload.get("blob") if isinstance(upload, dict) else None
    return all(
        value is None or is_plain_name(value)
        for value in (op.get("op_id"), op.get("queue_filename"), blob)
    )
