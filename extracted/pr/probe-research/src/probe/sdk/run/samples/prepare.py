"""One sample part made ready to journal: its task lifted out, turns fitted to the contract, logs and turns scrubbed,
the full log and per-token arrays put in bundles, token summaries computed and text over 64 KiB spilled to R2 (the
one spill helper, `write_spill` + `upload_spill`)."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ....generated.samples.part import FIELD_OWNERS
from ....generated.samples.samples import MAX_EXTRAS_BYTES
from ..losses import LossKind, RunLosses
from .dataset_row import fit_dataset_name, warn_missing_task_id
from .bundles import SAMPLE_FILE_MAX_BYTES, TEXT_ARTIFACT_KIND, BundleKind, Bundles, SampleFileTooLarge
from .tokens import PerTokenPolicy, pick_token_arrays, summarize_tokens
from .wire import (
    MAX_INLINE_TEXT_BYTES,
    MAX_LOG_BYTES,
    TASK_FIELDS,
    TASK_LABEL_CLEANERS,
    TASK_LABEL_FIELDS,
    TOKEN_INPUTS,
    cap_error_message,
    cap_failure_reason,
    cut_tail,
    fit_sampling,
    fit_tools,
    fit_turns,
    to_storable_text,
    get_default_seal_step,
    keep_last_turns,
    measure_bytes,
    scrub_part,
    split_log,
    strip_turn_capture,
    to_plain,
)

if TYPE_CHECKING:
    from ..run import Run


#: A text spilled to a temp file, waiting to be stored: (path, sha256, size in bytes).
PendingBlob = tuple[Path, str, int]


@dataclass
class PreparedPart:
    """A part ready to journal, the task item it lifted (first time only), whether it has_bundled
    for its step's bundles to close (its refs carry no sha256 until then), and the texts it spilled,
    stored by `store_blobs` after the writer's lock is released."""

    part: dict
    task: dict | None = None
    #: The task's (task_key, scenario) while it is on its way: `settle_tasks` says whether it went (C-6).
    task_identity: tuple[str, str] | None = None
    is_waiting_for_bundles: bool = False
    blobs: list[PendingBlob] = field(default_factory=list)


class PartPreparer:
    """Turns caller samples into parts. ``upload_text(path, sha256, size)`` stores one blob (the
    run's artifact door); ``scrub`` is the credential scrubber, str -> str. ``is_turn_capture_supported()`` is what
    this process already knows (never a request): when it says no, ``warn_stripped(names)`` is told which fields the
    send will take off. The part keeps them; the send-time gate decides (`wire.gate_turn_capture`, D7)."""

    def __init__(
        self,
        bundles: Bundles,
        *,
        scrub: Callable[[str], str],
        upload_text: Callable[[Path, str, int], bool],
        losses: RunLosses,
        spill_folder: Path | None = None,
        policy: PerTokenPolicy | None = None,
        is_turn_capture_supported: Callable[[], bool] = lambda: True,
        warn_stripped: Callable[[list[str]], None] = lambda names: None,
    ) -> None:
        self._bundles = bundles
        self._scrub = scrub
        self._upload_text = upload_text
        self._losses = losses
        self._spill_folder = spill_folder
        self._policy = policy or PerTokenPolicy.from_env()
        self._is_turn_capture_supported = is_turn_capture_supported
        self._warn_stripped = warn_stripped
        self._tasks_sent: set[tuple[str, str]] = set()
        #: Tasks lifted into an item whose write has not settled: a part of the same task meanwhile carries none.
        self._tasks_on_the_way: set[tuple[str, str]] = set()

    def prepare(self, sample: Any, *, role: str, seal_step: int | None) -> PreparedPart:
        """``sample`` as a part. Spilled texts are only written to temp files here: the caller stores them
        (`store_blobs`) outside its lock, so a slow upload holds no other producer thread (rl-scale C9)."""
        blobs: list[PendingBlob] = []
        prepared = PreparedPart(part={}, blobs=blobs)
        try:
            return self._prepare(sample, role=role, seal_step=seal_step, prepared=prepared)
        except BaseException:
            _delete_files(blobs)
            self.settle_tasks([prepared.task_identity], [])
            raise

    def settle_tasks(self, taken: list[tuple[str, str] | None], sent: list[tuple[str, str] | None]) -> None:
        """The tasks ``taken`` (`PreparedPart.task_identity`) settled: those ``sent`` (their item passed and its op was
        written) are never lifted again; the rest go with the next part of their task (C-6)."""
        self._tasks_sent.update(identity for identity in sent if identity is not None)
        self._tasks_on_the_way.difference_update(taken)

    def store_blobs(self, blobs: list[PendingBlob]) -> list[Exception]:
        """Store each spilled text through the run's artifact door (``upload_text`` is True once the file may go:
        its bytes stored, or copied into the outbox), then delete its file; the failures, one per text that raised.
        Otherwise the file is the only copy and stays (S2); the uploader says where."""
        failed: list[Exception] = []
        for blob in blobs:
            try:
                is_sent = self._upload_text(*blob)
            except Exception as exc:  # noqa: BLE001 -- one text never costs the rest
                failed.append(exc)
                is_sent = False
            if is_sent:
                _delete_files([blob])
        return failed

    def _prepare(self, sample: Any, *, role: str, seal_step: int | None, prepared: PreparedPart) -> PreparedPart:
        # A copy, NULs escaped and lone surrogates replaced (D19), before anything else: refs handed out below must stay
        # this dict's, and every encode below takes the text.
        part = prepared.part = to_storable_text(to_plain(sample))
        blobs = prepared.blobs
        part.setdefault("role", role)
        if seal_step is not None:
            part["seal_step"] = seal_step
        elif part.get("seal_step") is None:
            default = get_default_seal_step(part)
            if default is not None:
                part["seal_step"] = default
        prepared.task = self._take_task(part, prepared)
        fit_dataset_name(part)
        warn_missing_task_id(part)
        log_text = split_log(part)
        if log_text is not None:
            log_text, is_cut = cut_tail(log_text, MAX_LOG_BYTES)
            part["log_text"] = log_text  # scrubbed below with the tail and the turns
        if isinstance(part.get("turns"), list):
            part["turns"] = fit_turns(part["turns"])
        fit_tools(part)
        scrub_part(part, self._scrub)
        self._check_turn_capture(part)
        cap_error_message(part)
        cap_failure_reason(part)
        fit_sampling(part)
        if log_text is not None:
            ref = self._append_bundle(part, BundleKind.LOGS, part.pop("log_text").encode("utf-8"))
            if ref is not None:
                ref["is_cut"] = is_cut
                part["log"] = ref
                prepared.is_waiting_for_bundles = True
        if self._store_tokens(part):
            prepared.is_waiting_for_bundles = True
        self._store_long_text(part, "response", "response_blob", blobs)
        self._store_long_turns(part, blobs)
        return prepared

    def _check_turn_capture(self, part: dict) -> None:
        """D7: a server known not to store tool calls, reasoning and `turns_source` is named now, on the caller's
        thread; the part keeps them (the send takes them off). Unknown is never asked here: `log()` does no I/O."""
        if not self._is_turn_capture_supported():
            names = strip_turn_capture(dict(part))
            if names:
                self._warn_stripped(names)

    def _take_task(self, part: dict, prepared: PreparedPart) -> dict | None:
        """The task's own fields (prompt, label, dataset, full reward, name) come off the part; until this process
        sent a (task_key, scenario) they become one `tasks` item (one on its way at a time). A name, description or
        family alone never does: it waits for the part with the prompt, which a start part lacks (SkyRL)."""
        fields = {name: part.pop(name) for name in TASK_FIELDS if name in part}
        for name, clean in TASK_LABEL_CLEANERS.items():  # any caller's label, not only an integration's
            if name in fields and (value := clean(fields.pop(name))) is not None:
                fields[name] = value
        task_key = part.get("task_key")
        if not fields.keys() - set(TASK_LABEL_FIELDS) or not isinstance(task_key, str):
            return None
        scenario = part.get("scenario") or {}
        identity = (task_key, json.dumps(scenario, sort_keys=True, default=str))
        if identity in self._tasks_sent or identity in self._tasks_on_the_way:
            return None
        self._tasks_on_the_way.add(identity)
        prepared.task_identity = identity
        task = {"task_key": task_key, "scenario": scenario, **fields}
        self._store_long_text(task, "prompt", "prompt_blob", prepared.blobs)
        return task

    def _store_tokens(self, part: dict) -> bool:
        """Per-token arrays (``token_arrays`` / ``trainer_token_arrays``, or ``tokens`` given as
        arrays) into the step's tokens bundle; summaries computed whether or not they are kept."""
        has_bundled = False
        for wire_name, input_name in TOKEN_INPUTS.items():
            arrays = part.pop(input_name, None)
            given = part.get(wire_name)
            if arrays is None and isinstance(given, dict) and "sha256" not in given and "offset" not in given:
                arrays = part.pop(wire_name)
            if not isinstance(arrays, dict):
                continue
            picked = pick_token_arrays(arrays)
            stats = summarize_tokens(picked)
            if stats:
                part["token_stats"] = {**stats, **(part.get("token_stats") or {})}
            is_error = part.get("error_reason") is not None
            if picked and self._policy.should_keep(str(part.get("key")), is_error=is_error):
                payload = json.dumps(picked, separators=(",", ":"), default=float).encode("utf-8")
                ref = self._append_bundle(part, BundleKind.TOKENS, payload, name=wire_name)
                if ref is not None:
                    part[wire_name] = ref
                    has_bundled = True
        return has_bundled

    def _append_bundle(self, part: dict, kind: BundleKind, payload: bytes, *, name: str = "log") -> dict | None:
        """``payload`` into the step's ``kind`` bundle; None when no bundle could take it (a full disk, a member over
        the file cap): the part goes without ``name``, its reward kept (S4, N4)."""
        try:
            return self._bundles.append(kind, part.get("seal_step"), payload)
        except (OSError, SampleFileTooLarge) as exc:
            self._mark_cut(part, name, _say_why(exc), is_dropped=True)
            return None

    def _store_long_text(self, item: dict, name: str, blob_name: str, blobs: list[PendingBlob]) -> None:
        """A text over 64 KiB spilled to its blob; when the disk refuses the spill, its end inline (S4)."""
        value = item.get(name)
        if isinstance(value, str) and len(value.encode("utf-8")) > MAX_INLINE_TEXT_BYTES:
            blob = self._write_spill_text(item, name, value, blobs)
            if blob is None:
                item[name] = cut_tail(value, MAX_INLINE_TEXT_BYTES)[0]  # the end, where the answer is
            else:
                item[blob_name] = blob
                del item[name]

    def _store_long_turns(self, part: dict, blobs: list[PendingBlob]) -> None:
        """Turns over 64 KiB as one blob, the first ones left out past the file cap; when the disk refuses the
        spill, the last turns that fit go inline (S4). `turn_count` keeps saying how many there were."""
        turns = part.get("turns")
        if not (isinstance(turns, list) and turns and measure_bytes(turns) > MAX_INLINE_TEXT_BYTES):
            return
        part.setdefault("turn_count", len(turns))
        kept = keep_last_turns(turns, SAMPLE_FILE_MAX_BYTES)
        if len(kept) < len(turns):
            self._mark_cut(part, "turns", _say_why(SampleFileTooLarge()))
        blob = self._write_spill_text(part, "turns", json.dumps(kept, default=str), blobs)
        if blob is None:
            part["turns"] = keep_last_turns(kept, MAX_INLINE_TEXT_BYTES)
        else:
            part["turns_blob"] = blob
            del part["turns"]

    def _write_spill_text(self, item: dict, name: str, text: str, blobs: list[PendingBlob]) -> dict | None:
        """``text`` to a spill file, its head cut past the sample file cap (N4); its `BlobRef`, or None when the
        disk refused the file (S4)."""
        text, is_cut = cut_tail(text, SAMPLE_FILE_MAX_BYTES)
        if is_cut:
            self._mark_cut(item, name, _say_why(SampleFileTooLarge()))
        try:
            blob = write_spill(text, folder=self._spill_folder)
        except OSError as exc:
            self._mark_cut(item, name, _say_why(exc))
            return None
        blobs.append(blob)
        return {"sha256": blob[1], "size_bytes": blob[2]}

    def _mark_cut(self, item: dict, name: str, why: str, *, is_dropped: bool = False) -> None:
        """Count a field cut (or left out) on its way out; a part whose role owns `extras` names it there too."""
        self._losses.add(LossKind.SAMPLE_FIELDS, detail=f"{name} {'left out' if is_dropped else 'cut'}: {why}")
        if "key" not in item or item.get("role") not in FIELD_OWNERS["extras"]:
            return
        extras = dict(item.get("extras") or {})
        previous = extras.get("cut", {})
        extras["cut"] = {**previous, name: why} if isinstance(previous, dict) else None
        # The caller's extras come first: a note that would push them past 16 KiB (the contract refuses the part)
        # or overwrite their own `cut` is left off, counted, and their extras go untouched.
        if extras["cut"] is None:
            self._losses.add(LossKind.SAMPLE_FIELDS, detail="cut note left off: extras.cut is the caller's")
            return
        if _measure_extras(extras) > MAX_EXTRAS_BYTES:
            self._losses.add(LossKind.SAMPLE_FIELDS, detail="cut note left off: extras full")
            return
        item["extras"] = extras


def write_spill(text: str, *, folder: Path | None = None) -> PendingBlob:
    """Text over 64 KiB, whole, to a temp file (in ``folder``, else the temp dir) that `upload_spill` makes its own
    R2 object; the caller deletes it."""
    raw = text.encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    if folder is not None:
        folder.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix="probe-sample-text-", suffix=".txt", dir=folder)
    path = Path(name)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(raw)
    except BaseException:
        _delete_files([(path, digest, len(raw))])
        raise
    return path, digest, len(raw)


def upload_spill(run: Run, blob: PendingBlob, *, should_wait: bool = False) -> Any:
    """One spilled text through the run's artifact door, named by its sha256 (the part keeps `{sha256, size_bytes}`);
    what `log_artifact` returned. ``should_wait``: the upload ends before this returns (a rollout's export)."""
    return run.log_artifact(**get_spill_fields(blob), strict=False, **({"sync": True} if should_wait else {}))


def get_spill_fields(blob: PendingBlob) -> dict[str, Any]:
    """How a spilled text is filed (`log_artifact`'s name, path, kind, content type and meta)."""
    path, digest, size = blob
    return {"name": f"sample-text-{digest[:16]}.txt", "path": str(path), "kind": TEXT_ARTIFACT_KIND,
            "content_type": "text/plain", "meta": {"sample_blob": {"sha256": digest, "size_bytes": size}}}


def _measure_extras(value: Any) -> int:
    """Bytes as the contract counts extras (`check_extras`)."""
    return len(json.dumps(value, default=str).encode("utf-8"))


def _say_why(exc: BaseException) -> str:
    """Why a sample file could not be written, the same words for the same cause."""
    if isinstance(exc, SampleFileTooLarge):
        return "over the 72 MiB sample file cap"
    return f"the disk refused the file ({exc.strerror or type(exc).__name__})" if isinstance(exc, OSError) else str(exc)


def _delete_files(blobs: list[PendingBlob]) -> None:
    for path, _digest, _size in blobs:
        try:
            path.unlink()
        except OSError:
            pass
