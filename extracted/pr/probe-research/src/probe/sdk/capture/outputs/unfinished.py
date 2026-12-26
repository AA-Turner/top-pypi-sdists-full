"""What a sweep that was cut short left behind: what the run has already, and the rows that say on the run whether its
outputs are all sent (DESIGN.md, "When a sweep is over")."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ....generated.held_outputs import HELD_PREFIX, SWEEP_FEATURE, SWEEP_PREFIX, OutputSweep
from ...delivery.outbox.held.sweep_over import SWEEP_OVER_TAG
from ...held_files import mask_path
from ..logs.handover import ENDED_SUFFIX

#: `meta` of an output whose bytes the sweep did not read: which version of the file it is (`make_file_version`), so a
#: recovery neither sends it twice nor takes an older file of the same size for it.
VERSION_META_KEY = "file_version"
#: A sweep says on the run that it began when it has this much to send, or is still at it after this long. A smaller one
#: is over within a request or two, which saying so would double.
SAID_FROM_FILES = 50
SAID_FROM_BYTES = 50_000_000
SAID_AFTER_SECONDS = 1.0
#: In a window's record: the run was told that its outputs are not all stored.
PENDING_SAID_KEY = "is_pending_said"
#: The most a close waits to learn whether the server knows these rows. Its client has almost always asked already.
_ASK_SECONDS = 1.0


def make_file_version(size: int, mtime_ns: int) -> str:
    return f"{size}:{mtime_ns}"


@dataclass
class KnownFiles:
    """What the run has already, stored or in this machine's outbox, whatever the ledger says."""

    #: Real path -> digests of a `log_artifact` still queued.
    queued: dict[str, set] = field(default_factory=dict)
    #: Digests the script logged under a name of its own.
    stored: set[str] = field(default_factory=set)
    #: (artifact name, digest) of captured outputs: two outputs with the same bytes are two files.
    captured: set[tuple[str, str]] = field(default_factory=set)
    #: (artifact name, `make_file_version`) of captured outputs whose bytes were not read here: sent in parts, or a pointer.
    versions: set[tuple] = field(default_factory=set)
    #: (name, bytes printed) of logs in this outbox: a pod that took the run over queues one of the same name. The server
    #: lists none (`recovery._is_log_stored` asks for one).
    logs: set[tuple[str, int | None]] = field(default_factory=set)
    #: Captured outputs that went up though they looked like they hold a key: masked name to why (`meta.kept`).
    kept: dict[str, str] = field(default_factory=dict)

    def has(self, name: str, full: str, digest: str) -> bool:
        return (name, digest) in self.captured or digest in self.stored or digest in self.queued.get(full, ())

    def has_queued(self, rel: str, key: str, stats: list) -> bool:
        """The file of one line of the ledger, as it was then: its bytes need not be here to say so."""
        name = OUTPUT_PREFIX + rel
        return (name, key) in self.captured or (name, make_file_version(*stats)) in self.versions

    def note_op(self, op: dict) -> None:
        """One op of the run in the outbox."""
        upload, body = op.get("upload") or {}, op.get("body")
        if (upload.get("meta") or {}).get("capture") == CAPTURE_LOG:
            self.logs.add((upload["name"], upload["meta"].get("total_bytes")))
        if (upload.get("meta") or {}).get("capture") == CAPTURE_OUTPUTS:
            self._note_captured(upload["name"], upload.get("blob"), upload["meta"])
        elif upload.get("src_path"):
            self.queued.setdefault(os.path.realpath(upload["src_path"]), set()).add(upload.get("blob"))
        elif isinstance(body, dict) and (body.get("meta") or {}).get("capture") == CAPTURE_OUTPUTS:
            self._note_captured(body.get("name"), None, body["meta"])

    def note_row(self, row: dict) -> None:
        """One file of the run on the server. An upload opened and never confirmed holds no bytes, so it counts as
        nothing."""
        if row.get("status", "complete") != "complete":
            return
        digest, meta = row.get("content_hash"), row.get("meta") or {}
        if meta.get("capture") == CAPTURE_OUTPUTS:
            self._note_captured(row.get("name"), None if row.get("is_reference") else digest, meta)
        elif digest:
            self.stored.add(digest)

    def _note_captured(self, name: Any, digest: Any, meta: dict) -> None:
        if not str(name).startswith(OUTPUT_PREFIX):
            return  # the log, or a row about a file
        if digest:
            self.captured.add((name, digest))
        if meta.get(VERSION_META_KEY):
            self.versions.add((name, meta[VERSION_META_KEY]))
        if isinstance(meta.get("kept"), dict):
            self.kept[mask_path(name)] = str(meta["kept"].get("why"))


def list_queued_held_rows(journal: Any, run_id: str) -> list[dict]:
    """The rows about held files still in the outbox, as the server will answer them."""
    path = f"/v1/runs/{run_id}/artifacts"
    bodies = [op.get("body") for _file, op in journal.pending() if op.get("run_ref") == run_id and op.get("path") == path]
    return [body for body in bodies if isinstance(body, dict) and str(body.get("name")).startswith(HELD_PREFIX)]


def make_sweep_row(sweep: OutputSweep) -> dict[str, Any]:
    from ....models import ArtifactCreate
    from ...artifact.kinds import ArtifactKind

    row = ArtifactCreate(kind=ArtifactKind.OTHER, name=SWEEP_PREFIX + sweep.id, is_reference=False, meta=sweep.to_meta())
    return row.model_dump(mode="json", exclude_none=True)


class SweepRowsMixin:
    """Part of OutputCapture: its methods run with `self` the OutputCapture; compose() folds them into OutputCapture."""

    def _begin_sweep(self, files: dict[str, tuple[int, int]]) -> None:
        self._sweep_began_at = time.monotonic()
        self._sweep_file_count = len(files)
        self._is_sweep_said = False
        if len(files) >= SAID_FROM_FILES or sum(size for size, _mtime in files.values()) >= SAID_FROM_BYTES:
            self._say_sweep_began()

    def _say_if_slow(self) -> None:
        if not self._is_sweep_said and time.monotonic() - self._sweep_began_at >= SAID_AFTER_SECONDS:
            self._say_sweep_began()

    def _say_sweep_began(self) -> None:
        self._is_sweep_said = True  # once, whatever comes of it
        self._queue_sweep_row(self._make_sweep(file_count=self._sweep_file_count))

    def _make_sweep(self, **said: Any) -> OutputSweep:
        return OutputSweep(self._key, host=self.host, root=mask_path(self.root), **said)

    def _end_sweep(self, kept: dict[str, str], *, has_left: bool) -> None:
        """Every file of the sweep was looked at. ``has_left``: one of them is neither queued nor named, so the run's
        outputs are not over, and the record stays for a recovery. A recovery says the rest itself, as its last step."""
        self._kept, self._has_left = kept, has_left
        if self.recovery:
            return
        if has_left:
            self._say_if_unsaid()
        elif self._is_sweep_said or kept:
            self._has_left = not self._say_sweep_over()

    def _say_if_unsaid(self) -> None:
        if not self._is_sweep_said:
            self._say_sweep_began()

    def _say_sweep_over(self) -> bool:
        """The one place that says it. The row waits in the outbox until none of the run's captured files is left there
        (`outbox/held/sweep_over.py`), so it is true when it lands. False: the outbox did not take it."""
        sweep = self._make_sweep(
            is_over=True, kept=self._kept, missing=tuple(self._missing), missing_count=len(self._missing),
            unlisted_because=self._unlisted_because,
        )  # fmt: skip
        self._is_over_said = self._queue_sweep_row(sweep, tag=SWEEP_OVER_TAG)
        return self._is_over_said

    def _take_back_pending(self) -> None:
        """Another machine took this job for dead and told the run that its outputs are not all stored."""
        if not self._is_over_said and self._entry is not None and load_record(self._entry).get(PENDING_SAID_KEY):
            self._has_left = not self._say_sweep_over()

    def _note_missing(self, paths: list[str]) -> None:
        """What a recovery could not send. Not while another process of the run works in the folder: it wrote them again,
        or its own close does not find them either and says so."""
        self._missing = [] if paths and self._has_run_mate() else paths

    def _queue_sweep_row(self, sweep: OutputSweep, *, tag: str | None = None) -> bool:
        if not should_say_sweeps(self.client, self.journal):
            return True  # nobody will read it
        try:
            self._queue_row(make_sweep_row(sweep), tag=tag)
            return True
        except Exception:  # noqa: BLE001 -- a full disk: the files go up all the same
            return False


def _say_outputs_pending(
    client: Any, entry: Path, record: dict, *, journal: Any = None, key: dict[str, str] | None = None
) -> None:
    """Before the run reads `crashed`: its outputs are not all stored, until the recovery says they are. Once for a
    window. With no network, or no ``client``, it goes with the run's other writes, through ``journal`` or the outbox its
    record names, which keeps ``key`` or the client's while it waits. One that lands after "all stored" changes nothing
    (`fold_sweeps`)."""
    if record.get(PENDING_SAID_KEY) or _is_offline_record(record) or not should_say_sweeps(client, journal):
        return
    plan = _load_plan(record)
    sweep = OutputSweep(
        entry.stem, host=record.get("host"), root=mask_path(str(record.get("root"))),
        file_count=len(plan.files) if plan is not None else None,
        is_held_open=_helper_alive(record) and not Path(str(entry) + ENDED_SUFFIX).exists(),
    )  # fmt: skip
    run_id = str(record["run_id"])
    row = make_sweep_row(sweep)
    try:
        if client is None or not _is_sent(client, run_id, row):
            journal = journal or _open_journal(client, record, key)
            if journal is None or not entry.exists():  # over meanwhile, and the run says so
                return
            journal.append_http(
                "POST", f"/v1/runs/{run_id}/artifacts", row, run_ref=run_id, blocking=False, should_wait_for_lock=True,
            )  # fmt: skip
        rewrite_record(entry, **{PENDING_SAID_KEY: True})
    except Exception:  # noqa: BLE001 -- the report, or the recovery, matters more
        pass


def _is_sent(client: Any, run_id: str, row: dict) -> bool:
    """False: it can still go later. Raises what the server refuses for good."""
    from ...delivery.ops.classify import classify

    try:
        client.transport.post(f"/v1/runs/{run_id}/artifacts", row)
        return True
    except Exception as exc:
        if classify(exc) == "permanent":
            raise
        return False


def _open_journal(client: Any, record: dict, key: dict[str, str] | None) -> Any:
    from ...delivery.journal.journal import Journal
    from ...delivery.outbox.kept_key import KeptKey, keep_key_while_queued

    folder = record.get("journal_dir")
    if not folder or not os.path.isdir(folder):
        return None
    journal = Journal(folder, context=record.get("context") or {})
    if client is not None:
        keep_key_while_queued(journal, client.settings)
    elif key and (kept := KeptKey.find(folder)) is not None:
        journal.key_keeper = lambda: kept.save_if_missing(key)
    return journal


def should_say_sweeps(client: Any, journal: Any = None) -> bool:
    """Whether the run's server reads these rows. An older one only stores them, so no answer counts as a yes. An offline
    run's machine is never watched for them."""
    from ...delivery.transport.deadlines import deadline_scope

    if getattr(client, "_drains_by_hand", False) or (client is None and getattr(journal, "op_ceiling", None) == 0):
        return False
    if client is None:
        return True  # no credentials here: a later drain sends what this queues
    try:
        with deadline_scope(time.monotonic() + _ASK_SECONDS):
            return client.supports_feature(SWEEP_FEATURE) is not False
    except Exception:  # noqa: BLE001 -- not told in time
        return True
from probe.sdk.capture.outputs.host_registry import _helper_alive, load_record, rewrite_record  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.log import CAPTURE_LOG  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.queue import CAPTURE_OUTPUTS, OUTPUT_PREFIX  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.recovery import _is_offline_record, _load_plan  # noqa: E402 -- pieces need each other; the front door loads this one first
