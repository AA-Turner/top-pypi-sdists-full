"""SnapshotMixin, Run's methods: run.snapshot, and the same capture at a run's start with its network off the caller's
thread. A snapshot is the execution record (code as commit + diff, packages, machine), the diffs, and one row."""

from __future__ import annotations
import contextlib
import logging
import os
import sys
import tempfile
import time
import warnings
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from ... import errors
from ..launch import launch as _launch
from ...keep_secrets import keep_run_text, use_keep_reason
from ...capture import code as _snapshot
from ....foundation.safe_warn import safe_warn as _diagnostics
from ...capture.owndirs import CODE_PREFIX
from ...keep_secrets import keep_run_text
from ...capture.code.diff import NO_ANSWER, CaptureOptions, CodeSnapshot, StoredDiff, list_loaded_files, read_lockfiles
from ...capture.code.diff.diff import OPEN_TIMEOUT_SECONDS
from ...capture.logs import stream as _logstream
from ...capture.code.hand_set import HandSetSnapshot, NamedCode, capture_named_code
from probe.generated.code_state import CODE_DIFF_KIND, SNAPSHOT_ID_KEY, SUBMODULE_PATH_KEY
from probe.sdk.routes import WriteOp, path_for

logger = logging.getLogger(__name__)

#: A queued env_ref PATCH skips the persistence probe; `probe run check` verifies it later.
ENV_REF_QUEUED = (
    "probe: env_ref was queued, not confirmed: the backend-capability check is unavailable "
    "for this write. `probe run check` after the outbox drains verifies it."
)
#: What `/v1/server/features` declares on a server that stores commit + diff snapshots and merges records by section.
CODE_DIFF_FEATURE = "code_diff_snapshots"
#: A launch waits this long, at most, on requests of its snapshot while Probe does not answer.
LAUNCH_ASK_SECONDS = 5.0
#: Who captured a record's sections: the process that started the run's program, or the program itself.
WRITER_LAUNCH, WRITER_JOB = "launch", "job"


@dataclass
class CapturedSnapshot:
    """The local half of a snapshot. ``code`` holds a temporary folder until closed; None when only the packages and
    the machine were asked for."""

    code: CodeSnapshot | None
    writer: str
    deps: dict[str, Any] = field(default_factory=dict)
    hardware: dict[str, Any] = field(default_factory=dict)
    env_provenance: dict[str, Any] = field(default_factory=dict)
    #: When it was read, for every record made of it: one sent late is still not newer than a later snapshot.
    captured_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    #: Diffs already queued, by name and content (two submodules can hold the same change): a second pass sends only
    #: what changed.
    queued_diffs: set[tuple[str, str]] = field(default_factory=set)

    def build_record(self, *, is_code_only: bool = False, has_sections: bool = True) -> dict[str, Any]:
        """The record's body, named section by section so the server keeps the run's other sections (D74)."""
        sections = {"code": self.code.build_record_code() if self.code is not None else {}}
        if not is_code_only:
            sections |= {"deps": self.deps, "hardware": self.hardware}
        held = {name: value for name, value in sections.items() if value}
        named = {"sections": list(held), "writer": self.writer} if has_sections else {}
        # Never hashed: the server never pins it over a record captured later (review of #6875).
        return {**held, **named, "recorded_at": self.captured_at.isoformat()}


class SnapshotMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    #: This handle's snapshot named a commit: a job this launcher starts has no code to add (`job_record`).
    _has_recorded_commit = False
    #: Its commit is recorded, and git had no time for what differed from it: a job may still record its own code.
    _has_unread_changes = False

    def snapshot(
        self,
        *,
        cwd: str | None = None,
        include_env: bool = True,
        include_gpu: bool = True,
        venv: str | None = None,
        detect_venv: bool = False,
        upload: bool = True,
        max_upload_bytes: int | None = None,
        include: list[str] | None = None,
        reference_over_bytes: int | None = None,
        strict: bool | None = None,
        argv: list[str] | None = None,
        is_env_optional: bool = False,
        should_keep_launch: bool = False,
        git: str | None = None,
        repo: str | None = None,
        commit: str | None = None,
        path: str | None = None,
    ) -> dict:
        """Record the run's code, packages and machine now: the last pushed commit, one compressed diff of what
        differs from it, the installed packages and the GPUs. Your repository is only read.

        A folder git does not track stores no code; the run is then marked "code not tracked" until its code is in
        git and `probe code save RUN` records it. So is one where ten code files or more are new, and more than in git:
        those are named, not stored. A new or binary file over 1 MiB, a text change over 1 MiB, a file that looks like
        a key, and one git ignores are named, not stored. ``include`` adds files git ignores (up to 1 MiB each).

        ``venv`` / ``detect_venv`` choose WHICH environment is recorded. The default records this interpreter's,
        which is right only when this process runs the code. A caller that starts the code as a subprocess -- the
        CLI, or any launcher outside the training venv -- must pass ``detect_venv=True`` (or ``venv``), else it
        records its OWN packages. ``is_env_optional``: one that cannot be read is warned about and left out.

        A folder that is a copy of code git has somewhere else: ``git`` names the repository on this machine it was
        copied from (``commit``: at which commit, when known), and what differs is saved as above. For a repository
        this machine does not have, ``repo`` (https, ssh or ``git@host:owner/repo``), ``commit`` (in full) and ``path``
        (the folder of the repository these files are) name the commit, and the files' hashes are compared with it.
        A run that recorded a commit of its own keeps it and its changes, unless what is named holds the same files.
        A commit only `probe.init()` or `PROBE_GIT_*` names never replaces a recorded one: the packages and the machine
        are recorded then, and no code.

        ``argv`` is the command this run executes, when a caller launches a child; defaults to this process's.
        ``upload=False`` records the commit and the names of what changed, and says the changes were not saved.
        ``should_keep_launch``: a run whose launch is recorded keeps it and its packages; only the code is sent
        (`probe code save RUN`, whose own command line and packages say nothing of the run).
        ``max_upload_bytes`` and ``reference_over_bytes`` are accepted and unused: no file is copied any more.

        The record pins ``run.env_ref`` to its content hash (its own route, fold #7, T9.11). While Probe does not
        answer, or an older record of this run waits in the outbox, it is queued in the run's lane, so it lands in
        order. ``strict=True`` sends the older one first, or raises."""
        # The open's own snapshot queues first, so this one's record is the one the run ends with.
        self._settle_open_snapshot()
        cwd = get_absolute_folder(cwd) if cwd else None  # once: every part names one folder
        should_raise = strict is True or (strict is None and not self._client.fail_open)
        named = NamedCode.parse(git=git, repo=repo, commit=commit, path=path)
        is_code_only = should_keep_launch and venv is None and bool(self._launch) and self._is_taking_sections()
        recorded = self._load_recorded_code(should_raise=should_raise or should_keep_launch) if named is not None else {}
        if recorded is None:
            named, recorded = None, {}
        is_from_record = named is not None and named.details is not None and (
            has_own_commit(recorded) or (should_keep_launch and cwd is None))  # fmt: skip
        if is_from_record:
            if venv is not None:
                raise _snapshot.SnapshotError(
                    "a commit named after the run changes only its code, so no packages were read: give --venv in a "
                    "command of its own")  # fmt: skip
            if not self._is_taking_sections():
                raise _build_too_old_error()
            is_code_only = True
            code = load_saved_code(self._client, self.id, recorded, named.details, is_fenced=is_caller_fenced(), launch=self._launch)
            captured = CapturedSnapshot(code, WRITER_LAUNCH)
        else:
            captured = self._capture_snapshot(
                cwd=cwd, include_env=include_env and not is_code_only, include_gpu=include_gpu and not is_code_only,
                venv=venv, detect_venv=detect_venv, include=include, strict=should_raise,
                # `probe code save RUN`: the files the run's command names, not this one's.
                argv=argv or (read_launch_command(self._launch) if should_keep_launch else None),
                is_env_optional=is_env_optional, timeout=SNAPSHOT_TIMEOUT_SECONDS, named=named,
                is_named_strict=named is not None,
            )  # fmt: skip
        code = captured.code
        try:
            if named is None and (kept := self._find_kept_code(captured, should_raise=should_keep_launch)) is not None:
                if should_keep_launch:
                    raise _snapshot.SnapshotError("this run keeps the code it recorded. Nothing was changed")
                return self._record_without_code(captured, kept, argv=argv, cwd=cwd, is_strict=strict)
            check_same_files(recorded, code)
            if not code.repositories:
                code.list_files()
            if code.is_waiting_for_remote:
                code.ask_remotes()
            if should_keep_launch and isinstance(code, HandSetSnapshot) and code.missing_reason:
                raise _snapshot.SnapshotError(f"{code.missing_reason}. Nothing was changed")
            if not upload:
                code.drop_diffs()
            self._warn_new_holds(code)
            warn_code_state(code, self._get_ref())
            print_data_note(code)
            n_dropped = get_thread_drop_count()
            record, is_old_way = self._send_execution_record(
                captured.build_record(is_code_only=is_code_only, has_sections=self._is_taking_sections()), is_strict=strict)
            content_hash = record.get("content_hash") if record else None
            # Neither sent nor queued: the outbox refused the record (a full disk, below its floor; fix round 1, I2).
            # This thread's drops only: another thread's dropped metric is not this record (L3).
            is_record_dropped = record is None and get_thread_drop_count() > n_dropped
            launch_block = {} if is_code_only else self._pin_env_ref(
                content_hash, argv=argv, cwd=cwd, strict=strict, is_old_way=is_old_way)
            if is_code_only and content_hash is not None:
                self._pinned_env_ref = content_hash
            problem = self._queue_diffs_and_row(captured, launch_block, content_hash)
            if problem is not None and not should_raise:
                warn_code_state(code, self._get_ref())  # it changed since it was said above
            if should_raise or (record is not None and not self._client.async_writes):
                self._send_queued_code(should_raise=should_raise, snapshot_id=code.id)
            if should_raise and problem is not None:
                raise errors.TransportError(f"the run's code was not stored: {problem}")
        finally:
            code.close()
        self._has_recorded_commit = bool(code.repositories) or "base_commit" in code.build_record_code()
        self._has_unread_changes = code.has_unread_changes
        return build_snapshot_answer(captured, record, launch_block, is_record_dropped=is_record_dropped)

    def _find_kept_code(self, captured: CapturedSnapshot, *, should_raise: bool = False) -> RecordedCode | None:
        """The run's recorded code, when what was captured is only a commit `probe.init()` or the machine names and may
        not replace it. ``captured`` then has the packages and the machine alone. Probe did not answer: its code names no
        commit any more."""
        if not isinstance(captured.code, HandSetSnapshot):
            return None
        try:
            kept = load_kept_code(self._client, self.id, captured.code.details)
        except errors.RosError as exc:
            if should_raise:
                raise
            _diagnostics.warn(f"probe: the commit named for this run was not used: {exc}", stacklevel=4)
            captured.code.mark_unanswered()
            return None
        if kept is not None:
            captured.code.close()
            captured.code = None
            self._has_recorded_commit = True
        return kept

    def _should_ask_for_code(self) -> bool:
        """Whether this run may have code already; one just made has none, and costs no request."""
        has_record = self._has_recorded_commit or self.env_ref
        return bool(self.attached or has_record) or has_queued_record(self._client, self.id, should_scan_any_size=True)

    def _record_without_code(
        self, captured: CapturedSnapshot, kept: RecordedCode, *, argv: list[str] | None, cwd: str | None, is_strict: bool | None
    ) -> dict:
        """`snapshot()` of a run that keeps its code: its packages and machine, when the server merges by section."""
        record, n_dropped = None, get_thread_drop_count()
        if self._is_taking_sections() and (captured.deps or captured.hardware):
            record, _ = self._send_execution_record(captured.build_record(), is_strict=is_strict)
        is_record_dropped = record is None and get_thread_drop_count() > n_dropped
        launch_block = self._pin_env_ref((record or {}).get("content_hash"), argv=argv, cwd=cwd, strict=is_strict)
        return build_snapshot_answer(captured, record, launch_block, is_record_dropped=is_record_dropped, kept=kept)

    @keep_run_text
    def _capture_snapshot(
        self, *, cwd: str | None, include_env: bool = True, include_gpu: bool = True, venv: str | None = None,
        detect_venv: bool = False, include: list[str] | None = None, strict: bool = False,
        argv: Sequence[str] | None = None, is_env_optional: bool = False, timeout: float,
        named: NamedCode | None = None, is_named_strict: bool = False, since: int | None = None,
    ) -> CapturedSnapshot:  # fmt: skip
        """Everything read on this machine: the code, the packages, the machine. No network."""
        captured_at = datetime.now(timezone.utc)  # before the first file is read: a snapshot started later is newer
        code = capture_named_code(cwd, CaptureOptions(
            include=include or (), ignore=self._ignore_rules(cwd), argv=sys.argv if argv is None else argv,
            loaded_files=list_loaded_files(), is_fenced=is_caller_fenced(), timeout=timeout,
            since=since,
        ), named or self._named_code, is_strict=is_named_strict)  # fmt: skip
        try:
            self._warn_new_holds(code)
            if code.repositories and not is_caller_fenced():
                _snapshot.notice_old_snapshot_refs(code.root)
            captured = self._capture_machine(
                cwd, should_read_env=include_env, should_read_gpu=include_gpu, venv=venv, should_detect_venv=detect_venv,
                is_strict=strict,
                is_env_optional=is_env_optional, lockfile_folder=code.root,
            )  # fmt: skip
        except BaseException:
            code.close()
            raise
        captured.code, captured.captured_at = code, captured_at
        return captured

    def _load_recorded_code(self, *, should_raise: bool) -> dict[str, Any] | None:
        """The code the run has on Probe, which a commit named now may not replace. None when Probe did not answer a
        script: the snapshot then goes on without the name."""
        try:
            return load_recorded_code(self._client, self.id)
        except errors.RosError as exc:
            if should_raise:
                raise
            _diagnostics.warn(f"probe: the commit you named was not used: {exc}", stacklevel=4)
            return None

    def _warn_new_holds(self, code: CodeSnapshot) -> None:
        """Name each held file once: at the capture, and one that only the diff from the remote's answer holds."""
        held, allowed = code.take_new_holds()
        warn_credential_skips(held, allowed, run_ref=self.id)

    def _capture_machine(
        self, cwd: str | None = None, *, should_read_env: bool = True, should_read_gpu: bool = True, venv: str | None = None,
        should_detect_venv: bool = False, is_strict: bool = False, is_env_optional: bool = True,
        lockfile_folder: str | None = None,
    ) -> CapturedSnapshot:  # fmt: skip
        """The packages and the machine, with no code."""
        env = self._capture_env(cwd, venv, should_detect_venv, is_strict, is_env_optional) if should_read_env else {}
        deps, env_provenance = _snapshot.split_env_provenance(env)
        lockfiles = read_lockfiles(lockfile_folder or cwd or os.getcwd())
        if deps and lockfiles:
            deps = {**deps, "lockfiles": lockfiles}
        hardware = {"gpu": _snapshot.capture_gpu(), **_snapshot.capture_system()} if should_read_gpu else {}
        writer = WRITER_LAUNCH if should_detect_venv or venv is not None else WRITER_JOB
        return CapturedSnapshot(None, writer, deps, hardware, env_provenance)

    @staticmethod
    def _capture_env(cwd: str | None, venv: str | None, should_detect_venv: bool, is_strict: bool, is_optional: bool) -> dict:
        try:
            env = _snapshot.capture_env(cwd, venv=venv, detect_venv=should_detect_venv, strict=is_strict)
        except _snapshot.SnapshotError as exc:
            if not is_optional:
                raise
            _diagnostics.warn(f"auto-snapshot kept the code without its environment: {exc}", stacklevel=4)
            return {}
        # Said here, not in the CLI's display code: `probe exec` reaches this with no display layer, and an absent
        # environment that prints nothing is how a run reaches the record looking captured.
        if env.get("resolved_via") == _snapshot.UNRESOLVED_FALLBACK:
            _diagnostics.warn(
                "environment NOT captured: no virtualenv could be attributed to "
                f"{os.path.abspath(cwd or os.getcwd())}, and the interpreter ({env.get('python_executable')}) is outside "
                "it. Recording its packages would describe the launcher, not the run. Pass --venv PATH (SDK: venv=...), "
                "or activate the environment the code runs in.",
                stacklevel=4,
            )
        return env

    @property
    def _launch(self) -> dict[str, Any] | None:
        return ((self._data or {}).get("metadata") or {}).get("launch")

    def _is_taking_sections(self, *, should_ask: bool = True) -> bool:
        """Whether the server merges a record by section. One not asked yet, or that did not answer, is taken to: an
        older one ignores the two fields."""
        client = self._client
        if not should_ask:
            known = getattr(client, "_server_features_cache", None)
            return known is None or CODE_DIFF_FEATURE in known
        supports = getattr(client, "supports_feature", None)
        try:
            return True if not callable(supports) else bool(supports(CODE_DIFF_FEATURE))
        except Exception:  # noqa: BLE001 -- Probe did not answer: the record queues
            return True

    def _get_ref(self) -> str:
        return str(self.slug or self.id)

    def _send_execution_record(self, body: dict, *, is_strict: bool | None) -> tuple[dict | None, bool]:
        """Send the record now, its route setting the run's env_ref (T9.11): ``(answer, is_old_way)``.
        ``is_old_way``: a server without the route took it at the old door, so env_ref is still to
        PATCH (review of #6875, B1). The answer is None when it was queued in the run's lane instead,
        where it sets env_ref once it lands: Probe did not answer, or an older record of this run waits
        in the outbox (D2: sent around it, this record would land first and the older one put env_ref
        back). A strict send drains the run's lane first and raises if that record is still queued."""
        from ...delivery.sender import queue_only

        client = self._client
        is_supported = ask_record_route(client)
        if is_supported is False:
            return send_record_old_way(client, body), True
        should_raise = is_strict is True or (is_strict is None and not client.fail_open)
        # Strict scans an outbox of any size: the cap's "yes" would drain the whole lane for nothing (L1).
        is_record_queued = has_queued_record(client, self.id, should_scan_any_size=should_raise)
        if is_record_queued and should_raise:
            client.flush(run_ref=self.id)
            if has_queued_record(client, self.id, should_scan_any_size=True):
                raise errors.TransportError(
                    "an older code record of this run is still in the outbox; this snapshot was not sent"
                )
        elif (is_supported is None and not should_raise) or is_record_queued:
            with queue_only():
                client.write("POST", path_for(WriteOp.EXECUTION_RECORD, self.id), body, strict=is_strict)
            return None, False
        reply = client.send("POST", path_for(WriteOp.EXECUTION_RECORD, self.id), body, strict=is_strict)
        return (reply if isinstance(reply, dict) and reply.get("content_hash") else None), False

    def _pin_env_ref(
        self, content_hash: str | None, *, argv: list[str] | None, cwd: str | None, strict: bool | None,
        is_old_way: bool = False,
    ) -> dict:
        """PATCH the run's launch block, and its env_ref when the record went the old way (``is_old_way``: a
        server without the record route); returns the launch block. The route sets env_ref itself, and a run
        token may not PATCH it (review of #6875, S2)."""
        # Pin the real runs.env_ref column (FK to the execution record just
        # created). Launch ephemera ride the SAME patch as env_ref: one write, and
        # the metadata merge is client-side (read-modify-write) because RunPatch
        # REPLACES metadata. Single-writer per run is the operating assumption
        # (probe exec holds the run lock; SDK runs are process-bound).
        fields = get_launch_fields(self)
        with fields.lock:  # held to the queueing below: a later launch PATCH never carries an older view
            return self._send_launch_block(
                fields, content_hash, argv=argv, cwd=cwd, is_strict=strict, is_old_way=is_old_way
            )

    def _send_launch_block(
        self, fields, content_hash: str | None, *, argv: list[str] | None, cwd: str | None, is_strict: bool | None,
        is_old_way: bool,
    ) -> dict:
        """`_pin_env_ref` under the launch fields' lock: the fresh block, with what other parts of the run
        added to it (`config_inputs`, config-file errors), PATCHed with the env_ref."""
        launch_block = fields.build_block(_launch.build_launch_block(
            argv=argv,
            cwd=cwd,
            config=(self._data or {}).get("config"),
        ))
        fields.last_block = launch_block
        current_meta = (self._data or {}).get("metadata") or {}
        # A run whose row was never read (`probe code save` while Probe is down) has no metadata to merge into, and
        # RunPatch REPLACES metadata: its launch block is not sent rather than erasing the rest.
        patch_body: dict = {} if self._is_row_unread else make_metadata_patch(current_meta, {"launch": launch_block})
        if content_hash is not None:
            if is_old_way:
                patch_body["env_ref"] = content_hash
            # Before the write, so no reader sees the pin missing (the hardware rail's never-clobber check).
            self._pinned_env_ref = content_hash
        # Deliberately NOT sync. `finish()` orders its completeness check after
        # the drain precisely so this PATCH and the code-snapshot artifact are
        # observed together; forcing this one to land early would break that
        # ordering (tests/test_run_check_launch.py pins it) and put a round trip
        # on run open.
        #
        # The cost is that the env_ref persistence probe below -- which catches a
        # backend that accepts the field, ignores it and answers 200 -- only runs
        # when a row comes back. A queued write is the normal path, so it is logged,
        # not warned (a warning on every run); `probe run check` verifies it.
        if not patch_body:
            return launch_block
        data = self._client.write("PATCH", path_for(WriteOp.RUN_PATCH, self.id), patch_body, strict=is_strict)
        is_env_ref_patched = "env_ref" in patch_body
        if data is None and is_env_ref_patched:
            logger.debug(ENV_REF_QUEUED)
        if data:
            self._data = data
            if is_env_ref_patched and data.get("env_ref") != content_hash:
                message = (
                    "Probe API did not persist run.env_ref after snapshot "
                    f"(expected {content_hash}, got {data.get('env_ref')!r})"
                )
                if is_strict is True or (is_strict is None and not self._client.fail_open):
                    raise errors.CapabilityUnavailable("run.env_ref", message)
                warnings.warn(message, stacklevel=3)
        return launch_block

    def _queue_diffs_and_row(
        self, captured: CapturedSnapshot, launch_block: dict | None, content_hash: str | None = None
    ) -> str | None:
        """Queue the diffs, then the code-snapshot row, in a lane of their own: a storage outage never holds the run's
        metrics or its close, and the row never lands before its diffs' uploads are open, or given up for good (it would
        read as "changes not saved"). The record goes first, in the run's lane. Returns what the outbox refused, or None."""
        client, code = self._client, captured.code
        lane, problem = build_code_lane(self.id, code.id), None
        for diff in code.diffs:
            if (diff.name, diff.sha256) in captured.queued_diffs:
                continue
            why = self._queue_diff(diff, code.id, lane)
            if why is None:
                captured.queued_diffs.add((diff.name, diff.sha256))
            else:
                problem = why
                code.mark_not_stored(diff, why)
        lockfiles = captured.deps.get("lockfiles") or []
        meta = {
            **code.build_row_meta(),
            **({"n_lockfiles": len(lockfiles)} if captured.deps else {}),
            **({"env_ref": content_hash} if content_hash else {}),
            # WHICH environment the packages came from: never hashed (`split_env_provenance`).
            **({"env": captured.env_provenance} if captured.env_provenance else {}),
            **({"launch_errors": launch_block["errors"]} if launch_block and launch_block.get("errors") else {}),
        }
        body = {
            "kind": "code_snapshot",
            "name": "code-snapshot",
            # One uri across a row's rewrites, so the server updates it in place.
            "uri": f"probe-snapshot:{code.id}",
            "is_reference": True,
            "meta": client._redact(meta) if client._redact is not None else meta,
        }
        if not client._enqueue("POST", f"/v1/runs/{self.id}/artifacts", body, blocking=False, lane=lane):
            return problem or "the outbox did not take the code-snapshot row"
        client._after_enqueue()
        return problem

    def _queue_diff(self, diff: StoredDiff, snapshot_id: str, lane: str) -> str | None:
        """Copy one diff into the outbox; why it could not be, or None."""
        path = None
        try:
            with tempfile.NamedTemporaryFile(prefix=CODE_PREFIX, suffix=".diff.gz", delete=False) as handle:
                path = handle.name
                handle.write(diff.data)
            meta: dict[str, Any] = {SNAPSHOT_ID_KEY: snapshot_id}
            if diff.submodule_path is not None:
                meta[SUBMODULE_PATH_KEY] = diff.submodule_path
            if diff.kept is not None:
                meta["kept"] = diff.kept
            # Each file was checked on its own: one let through must not stop the whole diff at the upload's check.
            with use_keep_reason(diff.kept["why"]) if diff.kept is not None else contextlib.nullcontext():
                queued = self._client._enqueue_upload(
                    anchor="run", anchor_id=self.id, name=diff.name, src_path=path, inline_hash=True,
                    content_type="application/gzip", kind=CODE_DIFF_KIND, meta=meta, run_ref=self.id,
                    require_staged=True, blocking=False, lane=lane,
                )  # fmt: skip
        except (errors.RosError, OSError) as exc:
            return f"the diff could not be queued ({type(exc).__name__})"
        finally:
            if path is not None:
                with contextlib.suppress(OSError):
                    os.unlink(path)
        if queued and queued.get("staged"):
            self._client._after_enqueue()
            return None
        return (queued or {}).get("unstaged_reason") or "the outbox could not take the diff"

    def _send_queued_code(self, *, should_raise: bool, snapshot_id: str | None = None) -> None:
        """Deliver the diffs and the row now, for a caller that asked for its writes in hand."""
        client = self._client
        try:
            client.flush(run_ref=self.id)
        except errors.RosError:
            if should_raise:
                raise
            return
        if should_raise and has_queued_code(client, self.id, snapshot_id=snapshot_id):
            raise errors.TransportError("the run's code diff is still in the outbox: Probe did not take it")

    def _snapshot_at_launch(
        self, *, cwd: str | None = None, venv: str | None = None, detect_venv: bool = False,
        argv: list[str] | None = None, is_env_optional: bool = False, git: str | None = None, repo: str | None = None,
        commit: str | None = None, path: str | None = None,
    ) -> None:  # fmt: skip
        """The snapshot of a run's start (`client.run()`, `probe.init()`, `probe exec`): no network on this thread.

        Everything is read HERE and in the outbox before this returns (D60): the record, the launch details, the diff
        and the row, so a process killed a moment later still has them. `PendingSnapshot` then reads the changes git had
        no time for and asks the remote; what either gives is queued as the record, the diff and the row again. A run that
        may have code already is asked about first: a commit only the machine names never replaces it, and one named here
        only when it holds the same files."""
        named = NamedCode.parse(git=git, repo=repo, commit=commit, path=path)
        started_at = time.monotonic()
        self._settle_open_snapshot()  # an earlier one's late answer never lands on this one
        ask_seconds = LAUNCH_ASK_SECONDS - (time.monotonic() - started_at)
        captured = self._capture_snapshot(
            cwd=get_absolute_folder(cwd) if cwd else None, venv=venv, detect_venv=detect_venv, argv=argv,
            is_env_optional=is_env_optional, timeout=OPEN_TIMEOUT_SECONDS,
            named=named,
        )  # fmt: skip
        try:
            named_commit = self._ask_for_code(captured, named, ask_seconds) if self._should_ask_for_code() else None
            with queue_only():
                launch_block = self._pin_env_ref(None, argv=argv, cwd=cwd, strict=None)
        except BaseException:
            if captured.code is not None:
                captured.code.close()
            raise
        if captured.code is not None:
            self._queue_snapshot(captured, launch_block)
        elif self._is_taking_sections(should_ask=False):
            self._queue_record(captured)
        if named_commit is not None:
            self._start_named_commit(named_commit)

    def _ask_for_code(self, captured: CapturedSnapshot, named: NamedCode | None, seconds: float) -> CodeSnapshot | None:
        """Ask Probe, for ``seconds`` at most, whether the run has code of its own; see `_keep_recorded_code`."""
        ask_until, named_commit = time.monotonic() + seconds, None
        with deadline_scope(ask_until):
            if named is None:
                self._find_kept_code(captured)
            else:
                named_commit = self._keep_recorded_code(captured, named)
        if captured.code is not None and captured.code.state.reason == NO_ANSWER and _logstream.wanted_here():
            # The launch asks about its live log next: never a second wait on a Probe that hangs.
            _logstream.server_accepts(self._client, timeout=max(0.0, ask_until - time.monotonic()))
        return named_commit

    def _keep_recorded_code(self, captured: CapturedSnapshot, named: NamedCode) -> CodeSnapshot | None:
        """The rule of `snapshot(repo=)`, with no wait: a commit the run recorded where its code was is replaced only by
        the same files. ``captured`` then has no code; returned: the commit still to ask about."""
        code = captured.code
        if not code.is_set_by_hand:
            return None  # this folder is in git itself
        recorded = self._load_recorded_code(should_raise=False)
        if recorded is None:
            code.mark_unanswered()
            return None
        if not has_own_commit(recorded):
            return None
        asked = None
        try:
            if named.details is None:
                check_same_files(recorded, code)
                return None
            if not self._is_taking_sections():
                raise _build_too_old_error()  # it would take the code alone for the whole record
            asked = load_saved_code(self._client, self.id, recorded, named.details, is_fenced=is_caller_fenced())
        except (_snapshot.SnapshotError, errors.RosError) as exc:
            _diagnostics.warn(f"probe: the commit you named was not used: {exc}", stacklevel=4)
        code.close()
        captured.code, self._has_recorded_commit = None, True
        return asked

    def _start_named_commit(self, code: CodeSnapshot) -> None:
        captured = CapturedSnapshot(code, WRITER_LAUNCH)

        def queue_code() -> None:
            with detached():
                self._queue_record(captured, is_code_only=True)
                with queue_only():
                    self._queue_diffs_and_row(captured, None)

        self._pending_snapshot = PendingCommit(code, queue_code, deliver=self._build_deliver())
        self._pending_snapshot.start()

    def _build_deliver(self) -> Callable[[], None] | None:
        """What sends the queued code, for a client nothing else sends for."""
        is_sent_by_drainer = self._client.async_writes or getattr(self._client, "_drains_by_hand", False)
        return None if is_sent_by_drainer else lambda: self._send_queued_code(should_raise=False)

    def _queue_snapshot(self, captured: CapturedSnapshot, launch_block: dict | None) -> None:
        """Queue what was captured, and start the thread that asks the remote and queues what its answer changes."""
        code = captured.code
        has_sections = self._is_taking_sections(should_ask=False)
        try:
            with queue_only():
                self._queue_record(captured, has_sections=has_sections)
                self._queue_diffs_and_row(captured, launch_block)
        except BaseException:
            code.close()
            raise
        self._has_recorded_commit = bool(code.repositories) or "base_commit" in code.build_record_code()
        self._has_unread_changes = code.has_unread_changes

        def queue_again(is_record_changed: bool) -> None:
            with detached():  # the run's, not a unit's the settling thread has open
                if is_record_changed:
                    self._queue_record(captured, is_code_only=has_sections, has_sections=has_sections)
                with queue_only():
                    self._queue_diffs_and_row(captured, launch_block)

        def say_what_is_missing() -> None:
            self._warn_new_holds(code)
            warn_code_state(code, self._get_ref())

        self._pending_snapshot = PendingSnapshot(code, queue_again, say=say_what_is_missing,
                                                 note=lambda: print_data_note(code), deliver=self._build_deliver())
        self._pending_snapshot.start()

    def _queue_record(
        self, captured: CapturedSnapshot, *, is_code_only: bool = False, has_sections: bool = True
    ) -> None:
        with queue_only():
            self._client.write("POST", path_for(WriteOp.EXECUTION_RECORD, self.id), captured.build_record(
                is_code_only=is_code_only, has_sections=has_sections))

    def _snapshot_at_open(self) -> None:
        """`_snapshot_at_launch` in the process that runs the code; a client that asked for its writes in hand (sync
        writes, or strict) takes `snapshot()`."""
        if getattr(self._client, "async_writes", False) and self._client.fail_open:
            self._snapshot_at_launch()
        else:
            self.snapshot()

    def _settle_open_snapshot(self, wait_until: float | None = None) -> None:
        """Before a terminal status or another snapshot: give the remote's answer a moment (`PendingSnapshot.settle`,
        never past ``wait_until`` or this thread's `deadline_scope`). After this nothing of the start's snapshot can
        be queued."""
        from ...delivery.transport.deadlines import deadline_remaining

        for name in ("_job_record", "_pending_snapshot"):  # the job's record may start a pending snapshot
            if (capture := getattr(self, name, None)) is not None:
                scope_end = time.monotonic() + deadline_remaining(float("inf"))
                capture.settle(scope_end if wait_until is None else min(wait_until, scope_end))

    @property
    def _has_queued_record(self) -> bool:
        """The start's snapshot queued a record with this machine's hardware in it: no other may be made for that."""
        return getattr(self, "_pending_snapshot", None) is not None


def _build_too_old_error() -> errors.CapabilityUnavailable:
    return errors.CapabilityUnavailable("git details", "this Probe server is too old to take git details for a run")


def build_snapshot_answer(
    captured: CapturedSnapshot, record: dict | None, launch_block: dict, *, is_record_dropped: bool, kept: RecordedCode | None = None
) -> dict:
    """What `snapshot()` returns; ``kept``: the run's recorded code, when none was captured."""
    code = captured.code
    first = code.repositories[0] if code is not None and code.repositories else None
    if code is None:
        told = {"code": kept.code if kept is not None else {}, "code_state": kept.state if kept is not None else {}}
    else:
        told = {"code": code.build_record_code(), "code_state": code.state.to_meta(is_set_by_hand=code.is_set_by_hand)}
    return {
        "git": {"branch": first.branch, "head": first.head, "dirty": code.is_dirty} if first else None,
        "git_error": code.git_error if code is not None else None,
        **told,
        "diffs": [{"name": diff.name, "sha256": diff.sha256, "size_bytes": diff.size_bytes} for diff in (code.diffs if code else ())],
        "skipped": code.held if code is not None else [],
        "allowed": code.allowed if code is not None else [],
        "deps": captured.deps,
        "env_provenance": captured.env_provenance,
        "execution_record": record,
        "is_record_dropped": is_record_dropped,
        "content_hash": record.get("content_hash") if record else None,
        "launch": launch_block,
    }


def is_caller_fenced() -> bool:
    """Does this command run for a fenced caller (`env.CALLER_FENCED_ENV`, set by the service)?"""
    from ....foundation.service_api.env import CALLER_FENCED_ENV

    return os.environ.get(CALLER_FENCED_ENV) == "1"


from probe.sdk.run.launch.fields import get_launch_fields  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.metadata import make_metadata_patch  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.launch.program import get_absolute_folder  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.context.context import detached  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.files.snapshot_notices import print_data_note, warn_code_state, warn_credential_skips  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.files.saved_code import RecordedCode, check_same_files, has_own_commit, load_kept_code, load_recorded_code, load_saved_code, read_launch_command  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.files.snapshot_queue import SNAPSHOT_TIMEOUT_SECONDS, PendingCommit, PendingSnapshot  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.deadlines import deadline_scope  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.notices import get_thread_drop_count  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.sender import queue_only  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.files.record_route import ask_record_route, build_code_lane, has_queued_code, has_queued_record, send_record_old_way  # noqa: E402 -- pieces need each other; the front door loads this one first
