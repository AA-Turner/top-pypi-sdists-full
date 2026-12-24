"""What a sweep that was cut short left behind: what the run has already, and the rows that say on the run whether its
outputs are all sent (DESIGN.md, "When a sweep is over")."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any

from ....generated.held_outputs import HELD_PREFIX, SWEEP_FEATURE, SWEEP_PREFIX, OutputSweep
from ...delivery.outbox.held.sweep_over import SWEEP_OVER_TAG
from ...held_files import mask_path

#: `meta` of an output whose bytes the sweep did not read: which version of the file it is (`make_file_version`), so a
#: recovery neither sends it twice nor takes an older file of the same size for it.
VERSION_META_KEY = "file_version"
#: A sweep says on the run that it began when it has this much to send, or is still at it after this long. A smaller one
#: is over within a request or two, which saying so would double.
SAID_FROM_FILES = 50
SAID_FROM_BYTES = 50_000_000
SAID_AFTER_SECONDS = 1.0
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
    #: Captured outputs that went up though they looked like they hold a key: masked name to why (`meta.kept`).
    kept: dict[str, str] = field(default_factory=dict)

    def has(self, name: str, full: str, digest: str) -> bool:
        return (name, digest) in self.captured or digest in self.stored or digest in self.queued.get(full, ())

    def note_op(self, op: dict) -> None:
        """One op of the run in the outbox."""
        upload, body = op.get("upload") or {}, op.get("body")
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
        return self._queue_sweep_row(sweep, tag=SWEEP_OVER_TAG)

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
from probe.sdk.capture.outputs.queue import CAPTURE_OUTPUTS, OUTPUT_PREFIX  # noqa: E402 -- pieces need each other; the front door loads this one first
