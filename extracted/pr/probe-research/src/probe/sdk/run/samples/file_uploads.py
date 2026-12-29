"""One producer's sample files (bundles, spilled texts, an eval row's `files=`) through the run's artifact door. A
file goes only once its bytes are stored or copied into the outbox; an upload that ended as a pointer row is handed to
the outbox, which retries it (S2). Bundle names never repeat (D22)."""

from __future__ import annotations

import re
import tempfile
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ....foundation.safe_warn import safe_warn as _diagnostics
from ...artifact.filetype import kind_to_send
from ...delivery.journal.artifact_names.artifact_names import get_name_refusal, warn_skipped_name
from ..files.uploads import collect_unstored
from ..losses import LossKind
from ....generated.samples.part import FIELD_OWNERS
from .bundles import Bundle, get_artifact_kind
from .prepare import get_spill_fields
from .wire import get_default_seal_step
from .rollout.rollout import RolloutCapture

if TYPE_CHECKING:
    from ..run import Run

SAFE_NAME = re.compile(r"[^A-Za-z0-9_.-]+")
#: The part field naming an eval row's files (EL P5b); never sent itself (the contract has no such field).
FILES_FIELD = "files"
#: File keys the dashboard already reads as an input or a reference when a row has no `content`.
PURPOSE_ROLES = frozenset({"input", "source", "prompt", "reference", "ref"})


class FileUploads:
    """Uploads for one producer. ``record_failure(what, exc)`` is told of an upload that raised."""

    def __init__(self, run: Run, producer: str, record_failure: Callable[[str, Exception], None]) -> None:
        self._run = run
        self._producer = producer
        self._record_failure = record_failure
        #: Where the producer's files wait until stored or queued, and stay when neither: the outbox's disk.
        self.folder = Path(_get_spool_folder(run)) / "sample-bundles" / str(run.id) / SAFE_NAME.sub("_", producer)
        #: Outbox op id -> the file it reads in place (no room to copy it): removed once the op is sent.
        self._read_in_place: dict[str, Path] = {}
        self._has_warned_purpose = False

    def attach_files(self, samples: Iterable[Any], step: int | None, role: str) -> list[Any]:
        """``samples`` with each part's `files` map (``{"audio": probe.Audio(...), "ref": "ref.wav"}``) uploaded and
        named on its `environment` outputs (role = the `files` key), as a rollout's attached files are. Every file of
        the call is attached before any part waits on its uploads, so they upload together. A file that fails costs
        the part its files, never the part; a part whose role cannot name files (`environment`) sends none. Called
        outside the producer's lock (C9)."""
        parts = list(samples)
        captures: list[tuple[int, dict, RolloutCapture]] = []
        for index, sample in enumerate(parts):
            if not isinstance(sample, Mapping) or FILES_FIELD not in sample:
                continue
            part = {name: value for name, value in sample.items() if name != FILES_FIELD}
            parts[index] = part
            try:
                files = sample[FILES_FIELD]
                if not isinstance(files, Mapping):
                    raise TypeError(f"a sample's files= is a map of name -> probe.Audio / probe.Image / path, not "
                                    f"{type(files).__name__}")  # fmt: skip
                if not files or self._run.is_resumed_step(_get_seal_step(part, step)):
                    continue  # nothing to attach, or a relaunch's re-sent step the samples door drops (C-4)
                if str(part.get("role") or role) not in FIELD_OWNERS["environment"]:
                    raise ValueError(f"files= goes on a generator part, not a {part.get('role') or role} part")
                if part.get("environment"):
                    raise ValueError("a part with files= names its files there, not in its own environment")
                self._warn_unsaid_purpose(part, files)
                captures.append((index, part, self._attach_part_files(part, files, step)))
            except Exception as exc:  # noqa: BLE001 -- the part goes without its files
                self._record_failure("log files", exc)
        for index, part, capture in captures:
            parts[index] = RolloutCapture.update_part(part, capture.export())
        return parts

    def _warn_unsaid_purpose(self, part: Mapping[str, Any], files: Mapping[str, Any]) -> None:
        """Say once that a row holding both a file and a response never said which one the model made: Probe then
        shows the file as the output, which is wrong for a model that reads files (speech to text, captioning)."""
        unsaid = next((str(name) for name in files if str(name).lower() not in PURPOSE_ROLES), None)
        if self._has_warned_purpose or part.get("content") is not None or not part.get("response") or unsaid is None:
            return
        self._has_warned_purpose = True
        _diagnostics.warn(
            f"probe: sample {part.get('key')!r} has the file {unsaid!r} and a response, but not which one the model "
            f"made, so Probe shows the file as its output. If the model read it, add to the sample: \"content\": "
            f"{{\"inputs\": [{{\"kind\": \"file\", \"role\": \"{unsaid}\"}}], \"outputs\": [{{\"kind\": \"text\", "
            f"\"text\": RESPONSE}}]}}. If the model made it, list it under \"outputs\". Shown once."
        )

    def _attach_part_files(self, part: dict, files: Mapping[str, Any], step: int | None) -> RolloutCapture:
        """One part's files on a capture keyed by its `key`, each at the part's scheduled or consumed step, else
        the call's."""
        key = part.get("key")
        if not isinstance(key, str) or not key:
            raise ValueError("a sample with files= needs its key")
        file_step = next((value for value in (part.get("scheduled_step"), part.get("consumed_step"), step)
                          if isinstance(value, int) and not isinstance(value, bool)), None)  # fmt: skip
        capture = RolloutCapture(self._run, key)
        for name, value in files.items():
            capture.attach_media(str(name), value, role=str(name), step=file_step)
        return capture

    def upload_bundle(self, bundle: Bundle) -> bool:
        """One closed bundle; True once its file may go. Its name carries the write epoch and its digest (D22): a
        resume, a regrade or a backfill at the same step never reuses an earlier one's."""
        kind = get_artifact_kind(bundle.kind)
        name = (f"{kind}-{SAFE_NAME.sub('_', self._producer)}-e{self._run.write_epoch or 1}-step{bundle.step}"
                f"-p{bundle.part}-{(bundle.sha256 or '')[:16]}.gz")  # fmt: skip
        meta = {"sample_bundle": {"producer": self._producer, "step": bundle.step, "members": bundle.members}}
        return self._send_file("upload_bundle", {"name": name, "path": str(bundle.path), "kind": kind,
                                                 "content_type": "application/gzip", "step_index": bundle.step,
                                                 "meta": meta})  # fmt: skip

    def upload_text(self, path: Path, sha256: str, size: int) -> bool:
        """One spilled text; True once its file may go."""
        return self._send_file("log", get_spill_fields((path, sha256, size)))

    def _send_file(self, what: str, fields: dict[str, Any]) -> bool:
        """Upload one file; when that ended as a pointer row, hand it to the outbox. True when the file may go (its
        bytes stored, or copied into the outbox); False keeps it, the outbox reading it in place or, when nothing
        could take it, counted on `run.losses` with where it is and how to send it. A name Probe refuses is never sent
        or queued (refused on every resend, T2): warned once by name, and the file stays."""
        from probe.sdk.guard import raise_to_caller

        self._remove_sent()
        problem = get_name_refusal(fields["name"])
        if problem is not None:
            warn_skipped_name(fields["name"], problem)
            return False
        with collect_unstored() as unstored:
            try:
                with raise_to_caller("a sample's file"):  # a failure here hands the file to the outbox below
                    self._run.log_artifact(**fields, strict=False)
            except Exception as exc:  # noqa: BLE001 -- fail open: the outbox gets the file below
                self._record_failure(what, exc)
                unstored.append(fields["name"])
        if not unstored:
            return True
        is_staged = self._queue_file(what, fields)
        if is_staged is None:
            self._run.losses.add(LossKind.SAMPLE_FILES, detail=(
                f"not uploaded or queued; kept in {self.folder}: send each with "
                f"`probe artifact add {self._run.id} <file>`"))  # fmt: skip
        return bool(is_staged)

    def _queue_file(self, what: str, fields: dict[str, Any]) -> bool | None:
        """The file as an outbox upload, which retries it until stored (`probe outbox drain` sends it later from any
        process): True when the outbox copied it, False when it reads it in place (a short disk), None when nothing
        could take it."""
        client = self._run._client
        journal = getattr(client, "journal", None)
        if journal is None:
            return None
        path = fields["path"]
        try:
            queued = journal.append_upload(
                anchor="run", anchor_id=self._run.id, run_ref=self._run.id, name=fields["name"], src_path=path,
                inline_hash=True, content_type=fields["content_type"], kind=kind_to_send(fields["kind"]),
                meta=fields["meta"], step_index=fields.get("step_index"))  # fmt: skip
        except Exception as exc:  # noqa: BLE001 -- the file stays, counted by the caller
            self._record_failure(what, exc)
            return None
        if not queued.get("op_id"):
            return None
        if not queued.get("staged"):
            self._read_in_place[queued["op_id"]] = Path(path)
        after_enqueue = getattr(client, "_after_enqueue", None)
        if callable(after_enqueue):
            after_enqueue()
        return bool(queued.get("staged"))

    def _remove_sent(self) -> None:
        """Remove each file the outbox read in place once its op is neither waiting nor failed: sent."""
        if not self._read_in_place:
            return
        journal = self._run._client.journal
        try:
            open_ops = {op.get("op_id") for _, op in [*journal.pending(), *journal.failed()]}
        except Exception:  # noqa: BLE001 -- unknown: keep every file
            return
        for op_id in [op_id for op_id in self._read_in_place if op_id not in open_ops]:
            self._read_in_place.pop(op_id).unlink(missing_ok=True)


def _get_spool_folder(run: Run) -> str:
    journal = getattr(run._client, "journal", None)
    folder = getattr(journal, "dir", None)
    return str(folder) if folder else tempfile.gettempdir()


def _get_seal_step(part: Mapping[str, Any], step: int | None) -> int | None:
    """The step a part counts toward in its seal, as `PartPreparer` picks it (`resume.is_resumed_sample`)."""
    if step is not None:
        return step
    return part["seal_step"] if part.get("seal_step") is not None else get_default_seal_step(part)
